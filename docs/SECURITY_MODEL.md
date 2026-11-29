# Security model and limitations

Toasted Traveller is a local educational interpreter, not a hardened multi-tenant sandbox. Do not run untrusted `.toast` programs and assume hostile-code isolation. The language intentionally exposes no shell, arbitrary file access, arbitrary Python imports, sockets or dynamic attribute access. The `pentest` module is static fictional training data and never opens network connections.

The interpreter applies an instruction budget and bounds selected operations (range size, token length, truth-table width and scramble length). These controls reduce accidental resource exhaustion; they are not a formal resource-isolation boundary. Python remains the trusted implementation runtime.

`crypto.sha256` and `crypto.sha512` are hashes, not encryption. `crypto.secure_token` uses Python's cryptographically secure random source. Classical ciphers and encoding helpers are educational and should not protect real secrets.

Cube validity checks cubie permutation/orientation invariants. `cube.solve(sequence)` solves only a state generated from the solved cube by that known move sequence, by applying its inverse. It is not a general-purpose optimal or arbitrary-state solver.

Simulated pentest findings are invented and must never be represented as findings from a real host. Real testing requires explicit authorisation and independent verification.

## v0.3.0 security modules and external tools

The security modules distinguish offline analysis from live activity. `security.target()` and `security.scope()` create structured records. The Nmap adapter requires `authorised=true`, verifies that the target network is wholly contained in one allow-listed network, rejects broad network ranges, uses a fixed command line, and enforces a bounded timeout. It performs service inventory only; no NSE scripts or exploit functionality are enabled. This is a safety guardrail, not proof of authorisation.

Burp XML, Nmap XML, supplied HTTP data, event lists and local packet captures are treated as input evidence. Parsers do not establish that a reported issue is exploitable or that a host is compromised. Reports should preserve source and evidence hashes and independently validate all imported findings. `tshark` analysis is capped at 100 MiB and 60 seconds. Password candidate verification is offline, in-memory and restricted to unsalted common digests; it is not a password-storage audit system.

The Nmap and tshark adapters launch external programs with fixed argument lists and `shell=False`; Toast does not expose a general shell, arbitrary subprocess, network socket or arbitrary Python import primitive. Nevertheless, Toast is not a hardened sandbox: malicious `.toast` source and hostile input files should not be treated as isolated.
