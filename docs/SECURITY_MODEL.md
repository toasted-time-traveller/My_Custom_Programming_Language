# Security model and limitations

Toasted Traveller is a local educational interpreter, not a hardened multi-tenant sandbox. Do not run untrusted `.toast` programs and assume hostile-code isolation. The language intentionally exposes no shell, arbitrary file access, arbitrary Python imports, sockets or dynamic attribute access. The `pentest` module is static fictional training data and never opens network connections.

The interpreter applies an instruction budget and bounds selected operations (range size, token length, truth-table width and scramble length). These controls reduce accidental resource exhaustion; they are not a formal resource-isolation boundary. Python remains the trusted implementation runtime.

`crypto.sha256` and `crypto.sha512` are hashes, not encryption. `crypto.secure_token` uses Python's cryptographically secure random source. Classical ciphers and encoding helpers are educational and should not protect real secrets.

Cube validity checks cubie permutation/orientation invariants. `cube.solve(sequence)` solves only a state generated from the solved cube by that known move sequence, by applying its inverse. It is not a general-purpose optimal or arbitrary-state solver.

Simulated pentest findings are invented and must never be represented as findings from a real host. Real testing requires explicit authorisation and independent verification.
