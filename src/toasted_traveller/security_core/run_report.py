"""Reports on one program run: its findings, and the evidence ledger behind them."""
from __future__ import annotations

import html
import json
from datetime import datetime, timezone

ORDER = ("critical", "high", "medium", "low", "info")


def _data(vm, title):
    findings = sorted(vm.findings, key=lambda f: ORDER.index(f["severity"]))
    return {"title": title, "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "counts": {s: sum(f["severity"] == s for f in findings) for s in ORDER},
            "findings": findings, "ledger": vm.ledger.entries}


def _line(text):
    """One line of Markdown that cannot start a heading, table or HTML tag."""
    text = " ".join(str(text).split())
    for char in "\\`*_[]<>|#":
        text = text.replace(char, "\\" + char)
    return text


def _markdown(data):
    counts = ", ".join(f"{n} {s}" for s, n in data["counts"].items() if n) or "no findings"
    out = [f"# {_line(data['title'])}", "", f"Created {data['created_at']}. {counts}.", "", "## Findings", ""]
    if not data["findings"]:
        out += ["No findings were logged.", ""]
    for i, f in enumerate(data["findings"], 1):
        score = f" (CVSS {f['cvss']['score']})" if f.get("cvss") else ""
        out += [f"### {i}. {f['severity'].upper()}{score}: {_line(f['title'])}", ""]
        for label, key in (("Category", "category"), ("Confidence", "confidence"), ("Status", "status")):
            out.append(f"- **{label}:** {_line(f[key])}")
        cited = ", ".join(s["id"] for s in f.get("sources", []))
        out.append(f"- **Evidence:** {cited or 'none recorded'}")
        if f["description"]:
            out += ["", _line(f["description"])]
        if f["remediation"]:
            out += ["", f"**Fix:** {_line(f['remediation'])}"]
        out.append("")
    out += ["## Evidence ledger", ""]
    if data["ledger"]:
        out += ["| Id | Time | Tool | Line | Scope | Outcome | SHA-256 of result |", "|---|---|---|---|---|---|---"]
        out += [f"| {e['id']} | {e['time']} | {e['tool']} | {e['line']} | {_line(e['scope'] or ('none' if e['live'] else 'offline'))} | {_line(e['outcome'])} | `{e['sha256']}` |" for e in data["ledger"]]
        out += ["", f"Final chain hash: `{data['ledger'][-1]['hash']}`. Keep a copy elsewhere to detect later edits."]
    else:
        out.append("No tools were called.")
    return "\n".join(out) + "\n"


def _html(data):
    esc = lambda value: html.escape(str(value), quote=True)
    cards = []
    for f in data["findings"]:
        score = f" · CVSS {f['cvss']['score']}" if f.get("cvss") else ""
        cited = ", ".join(f'<a href="#{esc(s["id"])}">{esc(s["id"])}</a>' for s in f.get("sources", [])) or "none recorded"
        fix = f"<p><strong>Fix:</strong> {esc(f['remediation'])}</p>" if f["remediation"] else ""
        cards.append(f'<article class="{esc(f["severity"])}"><p class="tag">{esc(f["severity"].upper())}{score}</p>'
                     f'<h3>{esc(f["title"])}</h3><p>{esc(f["description"])}</p>{fix}'
                     f'<p class="meta">{esc(f["category"])} · confidence {esc(f["confidence"])} · evidence {cited}</p></article>')
    rows = "".join(f'<tr id="{esc(e["id"])}"><td>{esc(e["id"])}</td><td>{esc(e["time"])}</td><td>{esc(e["tool"])}</td>'
                   f'<td>{esc(e["line"])}</td><td>{esc(e["scope"] or ("none" if e["live"] else "offline"))}</td><td>{esc(e["outcome"])}</td><td><code>{esc(e["sha256"])}</code></td></tr>'
                   for e in data["ledger"])
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(data["title"])}</title><style>
body{{font:16px/1.55 system-ui,sans-serif;max-width:60rem;margin:3rem auto;padding:0 1rem;color:#241a12;background:#fffaf2}}
article{{background:#fff;border:1px solid #e4d5c0;border-left:6px solid #999;border-radius:6px;padding:.4rem 1rem;margin:1rem 0}}
.critical{{border-left-color:#7a0c2e}}.high{{border-left-color:#c0392b}}.medium{{border-left-color:#b9770e}}.low{{border-left-color:#2471a3}}
.tag{{font-weight:700;font-size:.85rem;margin-bottom:0}}h3{{margin:.2rem 0}}.meta{{color:#6a5a48;font-size:.9rem}}
.wide{{overflow-x:auto}}table{{border-collapse:collapse;font-size:.85rem}}td,th{{border:1px solid #e4d5c0;padding:.4rem;text-align:left}}
</style></head><body><h1>{esc(data["title"])}</h1><p>Created {esc(data["created_at"])}</p>
<h2>Findings</h2>{"".join(cards) or "<p>No findings were logged.</p>"}
<h2>Evidence ledger</h2><div class="wide"><table><thead><tr><th>Id</th><th>Time</th><th>Tool</th><th>Line</th><th>Scope</th><th>Outcome</th><th>SHA-256 of result</th></tr></thead><tbody>{rows}</tbody></table></div>
</body></html>
"""


def _sarif(data):
    """SARIF 2.1.0, which GitHub code scanning and many dashboards can read."""
    from .. import __version__
    level = {"critical": "error", "high": "error", "medium": "warning", "low": "note", "info": "note"}
    rules, results = {}, []
    for f in data["findings"]:
        rule = "toast/" + "-".join(f["category"].lower().split() or ["general"])
        rules.setdefault(rule, {"id": rule, "shortDescription": {"text": f["category"] or "general"}})
        text = f["title"] + (f": {f['description']}" if f["description"] else "")
        results.append({"ruleId": rule, "level": level[f["severity"]], "message": {"text": text},
                        "properties": {"severity": f["severity"], "confidence": f["confidence"], "remediation": f["remediation"],
                                       "evidence": [s["id"] for s in f.get("sources", [])]}})
    driver = {"name": "Toasted Traveller", "version": __version__, "rules": list(rules.values())}
    return json.dumps({"$schema": "https://json.schemastore.org/sarif-2.1.0.json", "version": "2.1.0",
                       "runs": [{"tool": {"driver": driver}, "results": results}]}, indent=2, ensure_ascii=False)


def render(vm, style="md", title="Toast security report"):
    data = _data(vm, title)
    styles = {"md": _markdown, "markdown": _markdown, "html": _html, "sarif": _sarif,
              "json": lambda d: json.dumps(d, indent=2, ensure_ascii=False)}
    if style not in styles:
        raise ValueError("report styles are md, html, json and sarif")
    return styles[style](data)
