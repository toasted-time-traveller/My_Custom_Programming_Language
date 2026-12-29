# Security model and limitations

## What Toast protects against

**Mistakes.** A wrong address, a forgotten deny list, a scan left running after the authorisation ran out, a token pasted into a report. Toast makes those fail loudly before anything is sent.

## What it does not protect against

**Hostile programs.** Toast is not a hardened sandbox. A program states its own scope, so someone who writes the program decides what it may touch. Do not run Toast code you do not trust, and treat hostile input files with the care you would give them in any Python program.

**Lack of permission.** `authorised: true` is a statement by the operator. Toast cannot check it. Get permission in writing first.

## The network

Live functions are `web.fetch`, `recon.ports`, `recon.dns_lookup`, `recon.tls_inspect` and `recon.inventory`. Before each contact:

1. `--no-network` must not be set, and a `within scope` block must be active.
2. The scope must be authorised and in date. Both are checked on entry; the date is checked again at each call.
3. Every active scope must allow the address or domain, and none may deny it. Nesting only narrows.
4. For a domain, the name is looked up once. If any answer is on a deny list, the request is refused. Otherwise Toast connects to the first address returned, not to the name, so a second lookup cannot change the destination.
5. The request counts against `max_requests` and waits for `rate`. Leaving and re-entering a scope does not reset the count. An Nmap run counts as one request, however many packets it sends.

A scope entry covers at most a /24 (IPv4) or /120 (IPv6). A domain entry covers its subdomains. Allowing a domain allows whatever address it resolves to, unless `deny` lists that address, and that may be infrastructure run by somebody else.

The scope is copied on entry, so later changes to the record have no effect. It covers what is *called* while the block runs. A function created inside and called afterwards has no access.

`web.fetch` sends GET, HEAD or OPTIONS only, verifies certificates, does not follow redirects, refuses a custom `Host` header and reads at most 2 MB. Certificates are always verified, so self-signed hosts need `SSL_CERT_FILE`. A GET can still change state on a badly built server. `recon.ports` completes TCP connections and sends no data. `recon.inventory` runs Nmap with fixed arguments (`-sV -T3 --top-ports 1000`), no scripts and a time limit.

There is no exploitation, brute-force, evasion or persistence feature.

## Files, environment and other programs

`fs.*` needs `--allow-read` or `--allow-write` for the file or its folder. Links are followed before checking. `env()` needs `--allow-env=NAME` and returns a sealed value.

These built-in paths do not need a permission:

- `save_journal()` writes `.toast-journal.json` in the current folder.
- `assessment` declarations and `security.assessment_*` write to `TOAST_HOME`.
- `network.tshark_summary(path)` lets `tshark` read a capture file you name, and returns only protocol statistics.
- `import` reads `.toast` files.

Nmap and tshark are started without a shell and with fixed argument lists.

## Secrets

Sealed values print as `<sealed>` everywhere: output, f-strings, JSON, errors, the ledger and reports. They are held in ordinary memory. `.reveal()` ends the protection, and a secret typed directly into a source file is as visible as the file. The prompt does not save lines containing `seal(` to its history.

The ledger stores tool arguments, shortened to 160 characters. A secret passed as plain text, or in a URL, will be recorded. Seal it.

## Evidence

Each ledger entry holds the time, tool, arguments, line, scope, outcome and SHA-256 of the result, plus the hash of the entry before it. Refused and failed live calls are recorded too.

The chain shows that a report was altered only to someone who holds an earlier copy of the final hash. Anyone who controls the whole file can rebuild it. Send the final hash to someone else if that matters.

Text, lists and maps remember their evidence through indexing, joining, slicing, f-strings, methods and rebuilding. Numbers and booleans do not. A citation means a value was *derived from* a tool result, not that the conclusion is right.

## Reading results

A finding is a lead to verify. Parsers and reviewers work on what you give them and do not prove that an issue is exploitable. `password.identify_hash` goes by shape alone. `password.audit` is a rough upper bound. `jwt.inspect` does not verify signatures. `pentest` data is invented.

The classical ciphers in `crypto` are for learning and protect nothing. `crypto.secure_token` uses the operating system's secure random source; `random_int`, `shuffle` and `choice` do not.
