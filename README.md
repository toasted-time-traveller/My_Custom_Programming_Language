# 🍞 Toasted Traveller

*A tiny language for curious minds, cryptic crumbs, cube turns and suspiciously well-buttered security labs.*

Toasted Traveller is a deliberately small interpreted programming language. It has its own lexer, parser, syntax tree, evaluator, scope rules, operators, standard-library namespaces and error handling. Python is the implementation language; **Toast is the language you write and execute**. Toast source is never passed to Python's `eval()` or `exec()`, and Python built-ins are not exposed wholesale.

This is a hobby language and learning playground, not a replacement for Python, a production security scanner or a speedcubing solver for arbitrary cube states.

## ✨ What's in the box?

- **A real language core:** variables (`toast` / `let`), numbers, strings, booleans, null, lists, maps, indexing, assignment, arithmetic, comparisons, boolean logic, functions, closures, conditionals, loops, `break`, `continue` and `return`.
- **A REPL and CLI:** run `.toast` files, experiment interactively, inspect variables, toggle tracing and review discoveries.
- **Crypto kitchen:** ROT/ROT13, Caesar, Atbash, Vigenère, XOR, Base32/Base64, hex, binary, URL encoding, Morse, frequency analysis, Caesar candidate ranking, layered decoding, SHA-256/SHA-512, HMAC-SHA256 and secure random tokens.
- **Maths and logic:** primes, factors, prime factors, GCD/LCM, Fibonacci, combinations, permutations, modular exponentiation, matrices and truth tables.
- **Cube lab:** a real cubie-state model for 3×3 face turns (`U R F D L B`), move parsing, state validity, scramble generation, inverse sequences, simplification and verified reversal of a *known scramble*.
- **Security sandbox:** fictional training targets, simulated port/service data, findings and challenge prompts. It sends no packets and does not execute payloads.
- **Traveller's Journal:** crumbs, achievements and secret discoveries, with an opt-in save file. The lab also has a challenge score, an Oracle hint system, a Labyrinth progression chain and a Nightmare mode with doubled rewards.
- **Easter eggs:** backwards `tnirp`, `unwrap`, `secret`, tea, and a few crumbs to follow.
- **Debugging:** execution trace, REPL variable inspection, bounded execution and useful errors.

## 🚀 Install

Python 3.10 or newer is required. No third-party runtime dependencies are required.

```bash
git clone https://github.com/YOUR-USERNAME/toasted-traveller.git
cd toasted-traveller
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\\Scripts\\activate
python -m pip install -e .
```

Run the REPL:

```bash
toast
```

Run a program:

```bash
toast examples/hello.toast
```

Trace execution or adjust the instruction limit:

```bash
toast --trace examples/crypto.toast
toast --max-steps 250000 examples/logic.toast
```

If you do not want to install the package, run from the project root with:

```bash
PYTHONPATH=src python -m toasted_traveller examples/hello.toast
```

## 🥪 Your first Toast program

```toast
# Variables can be declared with toast or let.
toast traveller = "Ada"
let steps = 3

print("Hello, " + traveller + "!")

fn double(number) {
    return number * 2
}

print("Double the steps: " + str(double(steps)))

if steps < 5 {
    print("Still a short journey.")
} else {
    print("Long way from the toaster.")
}
```

## 🧭 Language quick reference

| Feature | Syntax |
|---|---|
| Variable | `toast answer = 42` or `let answer = 42` |
| Reassignment | `answer = answer + 1` |
| Function | `fn add(a, b) { return a + b }` |
| Function alias | `bake add(a, b) { return a + b }` |
| Condition | `if x > 3 { ... } else { ... }` |
| While loop | `while x < 10 { x = x + 1 }` |
| For loop | `for item in [1, 2, 3] { print(item) }` |
| List | `["tea", "toast"]` |
| Map | `{"port": 443, "state": "open"}` |
| Index | `items[0]`, `report["port"]` |
| Module member | `crypto.sha256("toast")` |
| Comment | `# this is a comment` |
| Boolean | `true`, `false`, `and`, `or`, `not` |
| Null | `null` |

Statements are separated by a newline or semicolon. Blocks use braces. Strings support `\\n`, `\\t`, `\\r`, `\\\\`, `\\"` and `\\'` escapes.

### Types and semantics

Toast has `number`, `string`, `boolean`, `null`, `list`, `map` and `function` values. It defines its own truthiness and type names. `+` accepts two numbers, two strings or two lists; arithmetic operators require numbers. Equality is value-based. Lists and maps can be indexed and updated. Function calls use lexical closures. Names resolve through nested scopes.

There is no implicit Python expression evaluation, arbitrary attribute access, import statement, filesystem primitive, shell execution or network primitive in Toast programs. The standard-library modules are explicit, read-only namespaces.

## 🧪 The standard library

### `crypto`

```toast
let message = "Gur synt vf va gur sbhegu sbk."
print(crypto.rot(message, 13))
print(crypto.atbash("GSV JFRXP YILDM ULC"))
print(crypto.vigenere("LXFOPVEFRNHR", "LEMON", true))
print(crypto.base64_decode(crypto.base64_encode("crumbs")))
print(crypto.sha256("integrity check"))
print(crypto.frequency("frequency analysis"))
print(crypto.caesar_crack("Khoor, zruog!"))
```

`crypto.xor_text(text, key)` returns hex-encoded XOR bytes; `crypto.xor_hex(hex, key)` reverses that representation. Hashes are one-way digests, not encryption. Caesar-crack ranking is a simple English-frequency heuristic, not a language model. `decode_layers` tries common text encodings conservatively.

### `math`

```toast
print(math.is_prime(997))
print(math.prime_factors(360))
print(math.gcd(84, 30))
print(math.fibonacci(10))
print(math.comb(10, 3))
print(math.mod_pow(7, 128, 13))
print(math.matrix_multiply([[1, 2], [3, 4]], [[5], [6]]))
```

### `cube`

```toast
let scramble = cube.scramble(20, 7)
print("Scramble: " + scramble)
print(cube.apply(scramble))
let answer = cube.solve(scramble)
print("Solution: " + answer["solution"])
print("Verified: " + str(answer["verified"]))
```

The cube model tracks corner/edge permutations and orientations and validates the standard cubie invariants. The solver reverses a supplied scramble from the solved state. It **does not** solve an arbitrary unknown cube state, nor does this release model 2×2, 4×4 or mirror-cube mechanics. Those are planned extensions, not hidden claims.

### `pentest`

```toast
let report = pentest.scan("training-web")
print(report)
print(pentest.port("training-linux", 2049))
print(pentest.findings("training-web"))
print(pentest.challenges())
```

Only the named fictional targets are accepted. Results are static training data. No DNS lookups, sockets, scans, exploit attempts, password attacks or target contact occur. Challenge content is designed to teach reconnaissance thinking, web exposure, Linux/NFS concepts, cryptography and logic in a contained setting.

### `puzzle` and `forensics`

`puzzle` exposes the challenge catalogue, Oracle hints, scramble generation and known-scramble solving. `forensics.sample_report()` returns a fictional event timeline for analysis practice. `math.matrix_view()` renders a matrix as an aligned text grid.

```toast
print(math.matrix_view([[1, 20], [300, 4]]))
print(forensics.sample_report())
print(pentest.labyrinth())
print(pentest.nightmare())
```

### `logic`, `string` and `binary`

```toast
print(logic.truth_table(["A", "B", "C"]))
print(string.upper("traveller"))
print(binary.to_binary("toast"))
print(binary.from_binary("01110100 01101111 01100001 01110011 01110100"))
```

## 🥚 The backwards baker

`print()` prints normally. `tnirp()` prints the supplied text backwards. Use `unwrap()` to reverse it again:

```toast
tnirp("!olleH")
print(unwrap("!olleH"))
```

Try `secret("crumb")`, `secret("42")`, `secret("tea")`, `secret("traveller")` and `secret("toast")`. Not all the clues are in the help text. `crumb("found a hidden door")` adds a line to your Traveller's Journal; `crumbs()` or `journal()` reads it. `achievements()` lists unlocked discoveries. `save_journal()` explicitly writes `.toast-journal.json` in the current working directory. Nothing is written unless you call it.

## 🐞 REPL commands

| Command | Action |
|---|---|
| `:help` | Show language and REPL help |
| `:vars` | Inspect global bindings |
| `:trace` | Toggle execution tracing |
| `:journal` | Show journal entries |
| `:achievements` | Show discoveries |
| `:reset` | Start a fresh in-memory session |
| `:quit` / `:q` | Exit |

The interpreter enforces a step limit to prevent accidental infinite loops. Use `--max-steps` to change it. The trace is an execution trace, not a full interactive debugger: breakpoints, stepping controls and call-stack UI remain future work.

## 🧱 Architecture

```text
.toast source
    │
    ▼
Lexer ── tokens with source locations
    │
    ▼
Parser ── Toast AST
    │
    ▼
Tree-walking interpreter
    ├── Toast values / scopes / function closures
    ├── execution budget and tracing
    └── explicit Toast standard-library modules
          ├── crypto
          ├── math + logic
          ├── cube
          └── simulated pentest labs
```

The interpreter is intentionally tree-walking rather than bytecode-based. A bytecode VM is a sensible future experiment, not a requirement for Toast to be its own language. The implementation uses Python, just as many language runtimes are implemented in another language; the language semantics are Toast's own.

## 🧪 Tests

```bash
python -m pip install pytest
pytest -q
```

The test suite covers tokenisation, parsing, scope and functions, control flow, type rules, crypto helpers, cube move/state invariants, safe simulated labs, assessment models and persistence, scope enforcement, report escaping and CLI workflows.

## 🗺️ Roadmap

- [x] Independent lexer, parser, AST and interpreter semantics
- [x] REPL, CLI, trace output and bounded execution
- [x] Core values, maps, lists, functions, closures and loops
- [x] Crypto, maths, matrices, logic and encoding tools
- [x] 3×3 cubie state, move engine, scramble/inverse/simplify and known-scramble verification
- [x] Fictional pentest targets and challenge catalogue
- [x] Journal, achievements and Easter eggs
- [ ] Full beginner layer-by-layer / two-phase solver for arbitrary legal cube states
- [ ] 2×2, 4×4 and mirror-cube models
- [ ] Interactive breakpoints, step/next/continue and call-stack inspection
- [ ] More authored forensics, web, password-audit and privilege-escalation challenge chains
- [ ] User-defined modules and package manager
- [ ] Optional bytecode VM and disassembler

## 🔐 Safety and scope

Toasted Traveller is a learning toy. Its pentest lab is intentionally simulated and inert. Do not interpret the sample results as evidence about real systems. For real security testing, obtain explicit authorisation and use dedicated tools in a controlled environment.

## 📜 Licence

MIT. See [LICENSE](LICENSE).

---

## 🛡️ Toast becomes security-first (v0.3.0)

Toast now has a dedicated security domain layer. The goal is to make assessments readable, repeatable and evidence-led while keeping the language itself independent of Python semantics. Toast programs use Toast's lexer, parser, AST, values and interpreter; the security modules are explicit standard-library capabilities.

### Security modules

| Module | What it does |
|---|---|
| `security` | Creates `Target`, `Scope`, `Finding`, `Evidence` and `Report` records; scope checks and Markdown reports |
| `recon` | Parses Nmap XML and provides a bounded Nmap service-inventory adapter |
| `web` | Reviews supplied HTTP headers/text and imports Burp Suite XML issue exports |
| `password` | Hash-format identification, password quality heuristics and offline candidate verification |
| `exploit` | Explains common vulnerability classes and their defensive mitigations; no exploit launcher |
| `privilege` | Linux privilege-escalation review checklist |
| `forensics` | Event timeline ordering and string extraction, alongside the original sample report |
| `network` | Bounded `tshark` packet-protocol hierarchy summary for a local capture file |
| `stego` | Printable-string extraction and basic text inspection helpers |
| `opsec` | Heuristic review of supplied events for authentication, privilege, persistence and remote-access indicators |
| `pentest` | Existing fictional training targets, challenge chain, scoring, hints and labyrinth |

### A first security workflow

```toast
let target = security.target("Training web", "192.0.2.10", "Fictional lab host")
let scope = security.scope("Training scope", ["192.0.2.0/24"], false, "Offline exercise")

let headers = {
    "server": "ExampleServer/1.0",
    "content-type": "text/html"
}
let findings = web.headers(headers)
let report = security.report("Header review", target, findings, [])
print(security.report_markdown(report))
```

This example is fully offline. It analyses data supplied to Toast; it does not contact the target.

### Integrations and safety gates

**Nmap:** `recon.inventory(target, scope)` invokes Nmap only when it is installed and the target is contained within a caller-supplied scope created with `authorised=true`. The adapter uses fixed arguments for service inventory (`-sV`, `-T3`, top 1,000 ports, XML output), a 10–300 second timeout, and no caller-provided flags. It does not run NSE scripts, brute-force, exploit, evade or spoof. It is not a substitute for reviewing the scope and obtaining permission.

```toast
let target = security.target("My lab VM", "192.0.2.10")
let scope = security.scope("Approved lab", ["192.0.2.0/24"], true, "I own this isolated lab")
let inventory = recon.inventory(target, scope, 120)
print(inventory)
```

**Burp Suite:** export issues from Burp as XML and pass the exported XML text to `web.parse_burp_xml(...)`. Toast does not silently connect to Burp or modify its proxy configuration.

**Wireshark/tshark:** `network.tshark_summary("capture.pcapng")` reads a local capture using `tshark`, limits input to 100 MiB and execution to 60 seconds. It returns a protocol hierarchy summary, not a complete packet analysis.

**Metasploit and exploit research:** Toast provides a vulnerability-concept catalogue and defensive notes, not an automated exploit runner. Existing specialist tools remain responsible for their own execution and safety controls. Toast reports should distinguish imported tool output, static training data and Toast-generated analysis.

### Password and hash work

`password.identify_hash(value)` identifies likely formats by shape only; it cannot prove which algorithm generated a digest. `password.audit(value)` gives a deliberately rough length/character-space estimate and common-password checks, not a reliable crack-time prediction. `password.wordlist_check(hash, candidates, algorithm)` checks a caller-supplied in-memory list against unsalted MD5/SHA-1/SHA-256/SHA-512 digests. It performs no network requests and does not support salted/password-storage formats such as Argon2 or bcrypt.

### Important boundaries

- Live Nmap inventory is **off by default** and requires an explicit authorised scope containing the target. The bounded adapter rejects broad networks (IPv4 wider than `/24`, IPv6 wider than `/120`).
- Offline parsers and analyzers operate on data the user supplies. A finding is a lead to validate, not proof of a vulnerability or compromise.
- The interpreter is an educational local runtime, not a hardened sandbox for hostile `.toast` programs. Do not run untrusted source and assume Python-level isolation.
- The Nmap scope gate is a guardrail, not legal authorisation, and cannot establish ownership. Obtain permission independently before any live test.
- No stealth, persistence, credential theft, destructive payloads or unauthorised exploitation are implemented.

### New examples

- `examples/security_assessment.toast` — target/scope objects, header review and report generation.
- `examples/security_analysis.toast` — password review, vulnerability concepts, Linux checklist and event triage.

Run with `toast examples/security_assessment.toast` after installing the project in editable mode.

## 🧭 Toast Security Core (v0.4.0)

The next step is here: Toast now understands security assessment declarations as part of its own language. You can define targets, define explicit allow/deny scope, and create persistent assessment plans without dropping into Python.

### Native assessment syntax

```toast
target "training-web" {
    address: "192.0.2.10"
    description: "Documentation-only example target"
}

scope "training-scope" {
    allow: ["192.0.2.0/24"]
    deny: ["192.0.2.200"]
    authorised: false
}

assessment "baseline-review" {
    target: "training-web"
    scope: "training-scope"
    notes: "Initial review plan"
}
```

These declarations create validated records. An `assessment` is saved to a local SQLite database; it is a plan, not a scan. No network activity is triggered by declaring a target, scope or assessment.

You can attach findings and evidence through the security module:

```toast
let note = security.finding("Review note", "info", "manual", "A reviewer recorded this observation.", {}, "Verify it during the authorised assessment.")
security.assessment_add_finding("baseline-review", note)
let proof = security.evidence("operator-note", "A note or supplied evidence excerpt.")
security.assessment_add_evidence("baseline-review", proof)
```

### Persistent assessments

Assessment data is stored in `~/.toast/assessments.sqlite3`. Set `TOAST_HOME` to use a different state directory (handy for separate projects or test environments).

```bash
toast assessments list
toast assessments show <id-or-name>
toast assessments export <id-or-name> json
toast assessments export <id-or-name> md
# Also supported: html and csv

toast assessments status <id-or-name> in_progress
toast assessments finding-status <id-or-name> <finding-id> remediated
```

Assessment states are `planned`, `in_progress`, `completed` and `archived`. Finding states are `open`, `accepted`, `remediated` and `false_positive`. HTML exports escape supplied assessment content; CSV exports contain one row per finding.

### Tool diagnostics and adapters

```bash
toast doctor
```

The adapter registry currently detects Nmap, tshark and OWASP ZAP installations and exposes their declared capabilities. It is designed for future adapters and does not run arbitrary shell commands. Existing Nmap and tshark analysis functions retain their own bounded execution policies.

### Scope rules

A scope has an explicit allow-list and may also have a deny-list. Denied ranges always win. A target must fit completely inside an allowed range and must not overlap a denied range. Live operations additionally require `authorised: true`; that flag is an assertion supplied by the operator, not independent proof of permission.

### Compatibility

The existing `security.*`, `recon.*`, `web.*`, `password.*`, `forensics.*` and other 0.3.x module APIs remain available. `toasted_traveller.security` is now a compatibility facade while the security implementation moves into `security_core` in stages.

See [`docs/SECURITY_ARCHITECTURE.md`](docs/SECURITY_ARCHITECTURE.md), [`docs/SECURITY_MODEL.md`](docs/SECURITY_MODEL.md) for the trust model and [`examples/security_core.toast`](examples/security_core.toast) for a complete runnable example.

## 🧭 0.4.0 — Security Core

This release establishes the security-assessment foundation: native target/scope/assessment declarations, validated security records, SQLite persistence, a tool-adapter registry and multi-format reporting. Assessment declarations create plans only; they do not launch scans. Active adapters must independently revalidate scope immediately before use.

The next planned milestone is **0.5.0 — Reconnaissance & Web Security**, expanding asset discovery, DNS/TLS inspection, web assessment and supported tool integrations.

## 🧭 Reconnaissance & web security (0.5.0)

The 0.5.0 security toolkit adds practical reconnaissance and web-review helpers.
The static analyzers work entirely on data you provide; DNS and TLS checks are
explicitly opt-in and require an allow-listed domain plus an authorisation
assertion.

```toast
# Offline URL review — no request is sent.
let url_report = web.url_review("https://lab.example.test/login?next=/home")
print(url_report)

# Review supplied Set-Cookie values; cookie values are never returned.
let cookies = web.cookie_review(["session=redacted; Path=/; HttpOnly; Secure; SameSite=Lax"])
print(cookies)

# Review an OpenAPI JSON document (pass a parsed map or JSON string).
let api = web.openapi_review({"openapi": "3.1.0", "info": {"title": "Training API"}, "paths": {"/health": {"get": {"responses": {"200": {"description": "OK"}}}}}})
print(api)
```

Opt-in DNS and TLS helpers:

```toast
# Only use domains you are authorised to assess.
let dns = recon.dns_lookup("api.lab.example.test", ["lab.example.test"], true)
print(dns)
let certificate = recon.tls_inspect("api.lab.example.test", ["lab.example.test"], true)
print(certificate)
```

`recon.dns_lookup` performs system A/AAAA resolution. `recon.tls_inspect` makes a
TLS handshake to inspect the peer certificate; it does not send HTTP requests.
Both fail closed unless the hostname matches the explicit domain allow-list.
The `true` value is an operator assertion, not proof of permission. Do not use
these helpers against domains you do not own or have explicit permission to test.

`web.url_review`, `web.cookie_review`, and `web.openapi_review` are static
analyzers: they do not fetch URLs, validate live authentication, or prove that
an API enforces its declared security scheme. The existing `recon.inventory`
Nmap helper remains a bounded IP/CIDR-scope-gated service inventory. Burp XML
is supported as an import format; ZAP is detected by `toast doctor`, but a live
ZAP API integration is not yet implemented.
