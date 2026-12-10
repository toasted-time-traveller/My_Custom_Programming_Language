# Changelog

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
