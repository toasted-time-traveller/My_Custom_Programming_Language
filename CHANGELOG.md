# Changelog

## 0.6.0 — Enforced scopes and a full language

### Changes that can affect existing programs

- Live functions (`recon.inventory`, `recon.dns_lookup`, `recon.tls_inspect`) must run inside `within scope "..." { }`. Their old arguments still work there.
- Statements on one line need `;` between them. `let x = 5 7` was silently accepted.
- A bare name as a map key is text: `{host: 1}` means `{"host": 1}`. Use `{[host]: 1}` for a variable's value.
- `1 == true` is false, booleans cannot be map keys, and `not a == b` means `not (a == b)`.
- Keywords are lower case only.
- `type()` of a built-in is `function` and of a module is `module`.
- Text inside printed lists and maps has quotes.
- `return`, `break` and `continue` in the wrong place are found before the program starts.
- `--max-steps` counts calls and loop turns, and its default is 5,000,000.
- The Python function `Interpreter.execute` is gone; use `Interpreter.run_source`.

### Added

- **Language:** constants, `+=` and friends, f-strings, raw and multi-line text, lambdas, default, named and rest arguments, destructuring, comprehensions, slices, `match`, `try`/`catch`/`finally`, records with methods, generators, imports, `|>`, `??`, `?.`, `..`, `is`, `in`, bitwise operators, and methods on text, lists and maps.
- **Runtime:** a bytecode compiler and VM. Calls nest 10,000 deep.
- **Security:** enforced scopes with domains, expiry, budgets and rates; `finding` declarations; the evidence ledger; sealed values; file and environment permissions; `web.fetch` and `recon.ports`; modules `net`, `ioc`, `jwt` and `cvss`; run reports with SARIF.
- **Data:** `json`, `csv`, `re`, `time` and `fs`, and about 40 collection functions.
- **Tools:** `check`, `test`, `fmt`, `debug`, `dis`, `challenge`, `ledger` and `fortune`; completion and history at the prompt; Kate and VS Code highlighting.
- **Humour:** errors with jokes, `brew()`, more secrets. `--plain` or `TOAST_PLAIN=1` turns jokes off.

### Fixed since 0.5.0

- Fixed `y = xs[0]` (and any assignment whose value is an index expression) silently leaving `y` unchanged.
- Fixed `else if` chains: any number of branches, with a final `else`.
- Lists, maps, calls and parentheses may span lines and end with a trailing comma.
- Runtime errors now report `line:column`.
- Runaway recursion, over-nested source and digits such as `²` give Toast errors, not Python tracebacks.
- `break`/`continue` can no longer escape a function and affect the caller's loop.
- Standard-library modules are now read-only when indexed, as documented.
- `target`, `scope` and `assessment` work as variable names; a target and a scope may share a name.
- Large results such as `factorial(5000)` can be printed.
- The REPL ignores brackets inside strings and comments, and accepts multi-line lists and calls.
- Live-scope checks revalidate the scope record, so editing its map cannot exceed the network-width limits.
- `web.review` now reports `Set-Cookie` headers that lack `Secure`; the check could never fire before.

## 0.3.0 — Security-first expansion

- Added security-domain records for targets, explicit scopes, findings, evidence and reports.
- Added scope validation and a bounded, opt-in Nmap service-inventory adapter with fixed arguments and timeout.
- Added Nmap XML parsing and Burp Suite XML issue import.
- Added HTTP response-header and supplied request/response review helpers.
- Added hash-format identification, password quality heuristics and offline wordlist candidate verification.
- Added vulnerability-concept catalogue and Linux privilege-escalation review checklist.
- Added event timeline, printable-string extraction, packet hierarchy via local `tshark`, and heuristic OPSEC/event review.
- Preserved the original Toast language, crypto/math/cube modules, fictional pentest lab, challenges and Easter eggs.
- Added security workflow examples and expanded security model documentation.

## 0.2.0

- Expanded language features, cryptography, math, cube and simulated lab capabilities.

## 0.1.0

- Initial Toast language and training environment.

## 0.4.0 — Toast Security Core

- Introduced native `target`, `scope` and `assessment` declarations in Toast syntax.
- Added validated security-domain models for targets, scopes, findings, evidence and assessments.
- Added explicit scope deny-lists; denied networks override allow-lists and any overlap blocks a target network.
- Added a persistent SQLite assessment store with schema versioning, parameterised queries, and linked findings/evidence.
- Added assessment listing, inspection and JSON/Markdown export commands.
- Added an external-tool adapter registry, built-in Nmap/tshark/ZAP dependency descriptors, and `toast doctor` diagnostics.
- Began modularising the previous security layer into `security_core`; retained `security.py` as a backwards-compatible facade.
- Added security-core and native-DSL examples plus regression tests.
- Kept live network activity opt-in; creating an assessment is planning/persistence only and does not send packets.

## 0.4.0 — Security Core

- Introduced the `security_core` package with validated Target, Scope, Finding, Evidence and Assessment models.
- Added native `target`, `scope` and `assessment` declarations to Toast source files.
- Added fail-closed allow-list/deny-list validation and persistent SQLite assessment plans.
- Added an external-tool adapter registry and `toast doctor` diagnostics.
- Added assessment status and finding lifecycle commands.
- Added JSON, Markdown, HTML and CSV report exports. HTML output escapes assessment-supplied content.
- Preserved the 0.3.x security module API through a compatibility facade.
- Expanded automated tests for model validation, scope boundaries, persistence, exports and CLI workflows.

## 0.5.0 — Reconnaissance & Web Security

- Added an opt-in DNS resolver helper with explicit domain allow-list and authorisation gates.
- Added TLS certificate inspection using the system trust store; it performs a TLS handshake only and sends no HTTP request.
- Added offline URL hygiene, Set-Cookie attribute, and OpenAPI JSON structural reviews.
- Exposed the new helpers through Toast's `recon` and `web` namespaces while retaining the existing Nmap inventory, XML parser, web header review, request/response review and Burp XML import helpers.
- Added regression tests for authorisation gates, domain-boundary checks, secret-safe cookie output, URL parsing and OpenAPI review.
- DNS and TLS operations are opt-in; static analyzers remain offline. No ZAP API integration or active web crawler is claimed in this release.
