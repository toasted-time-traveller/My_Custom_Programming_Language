"""Safe, dependency-free exports for stored Toast assessment records."""
from __future__ import annotations
import csv
import html
import io
import json


def to_json(record) -> str:
    return json.dumps(record, indent=2, ensure_ascii=False, sort_keys=True)


def to_markdown(record) -> str:
    target = record.get("target") or {}
    lines = [
        f"# {record.get('name', 'Security assessment')}", "",
        f"- **Assessment ID:** `{record.get('id', '')}`",
        f"- **Status:** {record.get('status', 'unknown')}",
        f"- **Created:** {record.get('created_at', '')}",
        f"- **Updated:** {record.get('updated_at', '')}",
        f"- **Target:** {target.get('name', 'Not specified')} ({target.get('address', 'n/a')})",
        "", "## Scope", "",
        f"- **Authorised flag:** {bool((record.get('scope') or {}).get('authorised', False))}",
        f"- **Allowed:** {', '.join((record.get('scope') or {}).get('allowed', []))}",
        f"- **Denied:** {', '.join((record.get('scope') or {}).get('denied', [])) or 'None'}",
        "", "## Findings", ""
    ]
    findings = record.get("findings", [])
    if not findings:
        lines.append("No findings recorded.")
    for index, item in enumerate(findings, 1):
        lines += [
            f"### {index}. [{str(item.get('severity', 'info')).upper()}] {item.get('title', 'Untitled')}",
            "", f"- **Category:** {item.get('category', '')}",
            f"- **Confidence:** {item.get('confidence', 'unknown')}",
            f"- **Status:** {item.get('status', 'open')}", "",
            str(item.get('description', '')), "",
            f"**Remediation:** {item.get('remediation', 'Not supplied')}", ""
        ]
    lines += ["## Evidence", ""]
    evidence = record.get("evidence", [])
    if not evidence:
        lines.append("No evidence recorded.")
    for item in evidence:
        lines.append(f"- `{item.get('sha256', '')}` — {item.get('source', 'unknown source')} ({item.get('size', 0)} bytes)")
    if record.get("notes"):
        lines += ["", "## Notes", "", str(record["notes"])]
    return "\n".join(lines) + "\n"


def to_html(record) -> str:
    """Render escaped HTML; all assessment-supplied strings are untrusted."""
    esc = lambda value: html.escape(str(value), quote=True)
    target = record.get("target") or {}
    rows = []
    for item in record.get("findings", []):
        values = (item.get("severity", "info").upper(), item.get("title", ""),
                  item.get("category", ""), item.get("confidence", "unknown"),
                  item.get("status", "open"), item.get("description", ""),
                  item.get("remediation", ""))
        rows.append("<tr>" + "".join(f"<td>{esc(value)}</td>" for value in values) + "</tr>")
    if not rows:
        rows.append('<tr><td colspan="7">No findings recorded.</td></tr>')
    evidence_rows = "".join(
        f"<li><code>{esc(item.get('sha256', ''))}</code> — {esc(item.get('source', ''))} ({esc(item.get('size', 0))} bytes)</li>"
        for item in record.get("evidence", [])
    ) or "<li>No evidence recorded.</li>"
    return "\n".join([
        "<!doctype html>", '<html lang="en"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        f"<title>{esc(record.get('name', 'Security assessment'))}</title>",
        "<style>body{font:16px/1.55 system-ui,sans-serif;max-width:1100px;margin:3rem auto;padding:0 1rem;color:#20242a}table{border-collapse:collapse;width:100%;font-size:.9rem}th,td{border:1px solid #bbb;padding:.55rem;text-align:left;vertical-align:top}th{background:#eee}code{overflow-wrap:anywhere}.meta{background:#f4f5f6;padding:1rem;border-radius:.5rem}</style>",
        "</head><body>", f"<h1>{esc(record.get('name', 'Security assessment'))}</h1>",
        '<div class="meta">', f"<p><strong>Status:</strong> {esc(record.get('status', 'unknown'))}</p>",
        f"<p><strong>Target:</strong> {esc(target.get('name', 'Not specified'))} — {esc(target.get('address', 'n/a'))}</p>",
        f"<p><strong>Assessment ID:</strong> <code>{esc(record.get('id', ''))}</code></p>",
        "</div><h2>Findings</h2>",
        "<table><thead><tr><th>Severity</th><th>Title</th><th>Category</th><th>Confidence</th><th>Status</th><th>Description</th><th>Remediation</th></tr></thead><tbody>",
        *rows, "</tbody></table>", "<h2>Evidence</h2><ul>", evidence_rows,
        "</ul><h2>Notes</h2>", f"<p>{esc(record.get('notes', ''))}</p>",
        "</body></html>"
    ]) + "\n"


def to_csv(record) -> str:
    stream = io.StringIO(newline="")
    fields = ["id", "severity", "title", "category", "confidence", "status", "description", "remediation"]
    writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    for item in record.get("findings", []):
        writer.writerow({key: item.get(key, "") for key in fields})
    return stream.getvalue()


def render(record, fmt="json") -> str:
    formatters = {"json": to_json, "md": to_markdown, "markdown": to_markdown,
                  "html": to_html, "csv": to_csv}
    try:
        return formatters[str(fmt).lower()](record)
    except KeyError:
        raise ValueError("Export format must be json, md, html or csv") from None
