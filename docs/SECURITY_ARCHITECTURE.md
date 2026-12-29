# Security Core Architecture (0.4.0)

Toast's security implementation is moving from the original `security.py` module into a dedicated package. The public `toasted_traveller.security` module remains as a compatibility facade so existing 0.3.x programs continue to run.

## Package layout

```text
src/toasted_traveller/
├── security.py                 # 0.3.x compatibility facade
└── security_core/
    ├── __init__.py
    ├── models.py                # validated domain records
    ├── scope.py                 # allow/deny policy and target validation
    ├── store.py                 # SQLite persistence and schema versioning
    ├── adapters.py              # adapter interface, registry and tool descriptors
    └── legacy.py                # existing 0.3.x analyzers during migration
```

The next releases can migrate individual analyzers out of `legacy.py` without breaking the public Toast module names.

## Domain records

- `Target`: named IP address or CIDR, description and tags.
- `Scope`: allow-list, deny-list, authorisation assertion and notes.
- `Finding`: severity, category, description, confidence, status and remediation.
- `Evidence`: source, content, observation timestamp, size and SHA-256 integrity digest.
- `Assessment`: target/scope references, lifecycle status, notes, findings and evidence.

The model layer is deliberately independent of the language parser. Python integrations and Toast declarations share the same domain rules.

## Persistence

`AssessmentStore` uses SQLite with foreign keys, WAL mode, parameterised statements and a schema-version marker. The default database is `~/.toast/assessments.sqlite3`; `TOAST_HOME` changes the state directory. Findings and evidence are linked to assessments. Assessment identifiers are UUIDs; names are human-readable lookup aliases.

## Scope policy

A target must be wholly contained by one allow-listed network. Any overlap with a denied network rejects the target. Address-level checks apply both allow and deny lists. The `authorised` property is an operator assertion and cannot independently prove permission. Live adapters must call scope validation immediately before performing an operation.

## Adapter contract

Third-party Python packages may expose adapters through the `toasted_traveller.adapters` entry-point group. An adapter subclasses `Adapter` and declares a stable name, executable, description and capabilities. It owns any command construction and must not accept arbitrary shell strings. The registry rejects duplicate names and non-Adapter objects. Toast does not automatically load third-party entry points during ordinary interpretation.

The built-in registry currently detects Nmap, tshark and OWASP ZAP installations. The registry is a discovery/extension foundation; it does not imply that every listed tool has a complete execution integration yet.

## Native language declarations

`target`, `scope` and `assessment` are statement forms parsed by Toast's own lexer/parser. An assessment declaration creates a persistent plan only. Active network actions remain separate function calls and must enforce authorisation and scope.

## Assessment lifecycle and reporting (0.4.0)

Assessment records are stored in SQLite under `TOAST_HOME` (default `~/.toast`). The store uses parameterised SQL, foreign keys and WAL mode. Assessment plans are not scans: declaring a target, scope or assessment does not initiate network activity. Scope allow-lists and deny-lists are validated before a plan is persisted.

The CLI supports listing, inspecting, changing assessment status, changing finding status, and exporting records as JSON, Markdown, HTML or CSV. HTML exports escape all assessment-controlled strings. Finding states are `open`, `accepted`, `remediated` and `false_positive`; assessment states are `planned`, `in_progress`, `completed` and `archived`.

Third-party adapters are discovered through the `toasted_traveller.adapters` Python entry-point group. An adapter must subclass `security_core.Adapter`, declare its capabilities and own its argument construction. Merely registering or discovering an adapter does not grant permission to perform live activity. Every active adapter must independently validate the current Target and Scope immediately before execution.

## Reconnaissance and web analysis (0.5.0)

The `recon` namespace adds `dns_lookup(host, allowed_domains, authorised)` and
`tls_inspect(host, allowed_domains, authorised, port, timeout)`. Both require an
explicit `authorised=true` assertion and a hostname contained by a domain
allow-list (including label-boundary validation). DNS performs system A/AAAA
resolution only. TLS performs a certificate-verified handshake only; it does not
send an HTTP request, enumerate ports, follow redirects or crawl a site. The
operator's assertion is not independent proof of permission.

The `web` namespace adds offline `url_review`, `cookie_review`, and
`openapi_review` helpers. They inspect supplied strings/maps and do not contact
the described service. Cookie values are omitted from results. OpenAPI review
checks declared security requirements and basic structural issues; a declared
security scheme is not proof of effective enforcement. Existing Nmap inventory
remains a bounded, separately gated integration.

## Enforced scopes (0.6.0)

Toast programs now reach live functions through `toasted_traveller.stdlib.live`, which requires an active `within scope` block and checks every contact with `toasted_traveller.policy`. The Python functions described above keep their own gates and are called underneath, so both checks apply. Scope records gained `domains`, `expires`, `max_requests` and `rate`. `run_report.py` renders one run's findings and ledger as Markdown, HTML, JSON or SARIF; `reporting.py` still renders saved assessments.
