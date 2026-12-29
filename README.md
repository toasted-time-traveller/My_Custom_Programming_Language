# 🍞 Toasted Traveller

*A security language with a sense of humour.*

Toast is a small programming language for security work: triaging logs, reviewing headers and tokens, checking hosts you are allowed to check, and writing up what you found. Three things make it different:

1. **The language enforces your scope.** Code that touches the network runs inside `within scope "..." { }` or not at all.
2. **Values remember their evidence.** A finding automatically cites the tool calls it was built from.
3. **It is allowed to be funny.** Errors come with a source line, a hint and a bad joke. (`--plain` removes the jokes.)

It has its own lexer, parser, compiler and bytecode VM. Python is the implementation language; Toast source is never passed to Python's `eval()` or `exec()`. There are no third-party runtime dependencies.

```toast
scope "lab" {
    allow: ["192.0.2.0/24"]
    deny: ["192.0.2.200"]
    domains: ["lab.example.test"]
    authorised: true
    expires: "2027-01-31"
    max_requests: 200
}

within scope "lab" {
    let page = web.fetch("https://app.lab.example.test/")
    let serious = web.headers(page.headers) |> filter(f => f.severity == "high")

    if serious.len() > 0 {
        finding "Important security headers are missing" {
            severity: "high"
            evidence: serious
        }
    }
}
```

## Install

Python 3.10 or newer.

```bash
python -m venv .venv && source .venv/bin/activate
python -m pip install -e .
toast                              # interactive prompt
toast examples/tour.toast          # five-minute tour
```

Without installing: `PYTHONPATH=src python -m toasted_traveller examples/tour.toast`

## The language in one page

```toast
# Variables. `toast` is another word for `let`; `burnt` for `const`.
let ports = [443, 22, 8080]
const LIMIT = 1024

# Functions: defaults, named arguments, ...rest, closures. `bake` is another word for `fn`.
fn greet(who, loudly = false) {
    let text = f"Hello, {who}"
    return text.upper() if loudly else text
}
greet("baker", loudly: true)

# Pipelines pass a value along as the first argument.
ports |> filter(p => p < LIMIT) |> sort |> join(", ") |> print

# Take things apart.
let {host, ports: [first, ...others]} = {host: "a", ports: [22, 80, 443]}
let squares = [n * n for n in 1..10 if n % 2 == 0]

# Match on values, ranges, types and shapes.
fn rate(thing) {
    return match thing {
        22 => "ssh"
        80 | 443 => "web"
        1..1023 => "well known"
        {severity: "high" | "critical", title} => f"urgent: {title}"
        [only] => f"a list of just {only}"
        n is number if n < 0 => "negative"
        _ => "no idea"
    }
}

# Your own types.
record Host {
    ip,
    open = []
    fn risky() { return any(self.open, p => p in [21, 23, 445]) }
}
print(Host("192.0.2.9", open: [23]).risky())

# Errors are values. `burn` is another word for `throw`.
try {
    burn "the toast"
} catch e {
    print(e.kind, e.message, e.line)
} finally {
    print("scrape")
}

# Generators, and tests that live beside the code.
fn naturals() {
    let n = 0
    while true {
        yield n
        n += 1
    }
}
print(naturals().take(3))

test "naturals start at zero" {
    assert_equal(naturals().take(1), [0])
}
```

`import "tools.toast" as tools` and `import { helper } from "tools.toast"` load other files. The [language specification](docs/LANGUAGE_SPEC.md) has every rule.

## Security features

### Scopes

A `scope` says what may be tested. It needs `allow` (addresses or CIDR ranges, at most a /24 for IPv4 or /120 for IPv6), `domains`, or both. `deny` always wins. `expires`, `max_requests` and `rate` (requests per second, default 20) are optional.

These functions are **live** and only work inside `within scope`:

| Function | What it does |
|---|---|
| `web.fetch(url, method, headers, timeout)` | One GET, HEAD or OPTIONS request; redirects are reported, never followed |
| `recon.ports(host, ports, timeout)` | TCP connection test for up to 128 ports |
| `recon.dns_lookup(host)` | Address lookup |
| `recon.tls_inspect(host, port: 443)` | TLS certificate details |
| `recon.inventory(target)` | Nmap service inventory with fixed, bounded arguments |

A function defined inside the block and called later is refused. So is one called through a callback or a generator that outlives the block. Nested scopes can only narrow. Editing a scope's record after entering it changes nothing.

`authorised: true` is your statement that you have permission. Toast cannot check that it is true.

### Findings and evidence

```toast
let issues = web.headers({server: "ExampleServer/1.0"})

finding "Missing HSTS" {
    severity: "high"
    category: "web-headers"
    evidence: issues[0]
    remediation: "Send Strict-Transport-Security over HTTPS."
}
print(origin(issues[0]))
```

Tool results are written to a hash-chained ledger, and the text, lists and maps they contain remember their entry. Findings cite those entries. Give a finding `cvss: "CVSS:3.1/AV:N/..."` instead of a severity to have it scored, or `assessment: "name"` to store it in a saved assessment.

```bash
toast hunt.toast --report hunt.html --report hunt.json --report hunt.sarif
toast ledger hunt.json             # is the chain intact?
```

### Secrets

`seal(value)`, `input_secret(prompt)` and `env(name)` give sealed values. They print as `<sealed>`, are left out of the ledger and reports, and can go into `web.fetch` headers, `password.audit` and the `crypto` hash functions. `.reveal()` opens one deliberately.

### Permissions

A program can read or write files and environment variables only where the command line says so:

```bash
toast hunt.toast --allow-read=logs --allow-write=out --allow-env=API_TOKEN
toast hunt.toast --no-network      # refuse all live calls, even in scope
```

## Commands

| Command | |
|---|---|
| `toast FILE [-- ARGS]` | Run a program |
| `toast check FILE...` | Find unknown names and syntax errors without running anything |
| `toast test [PATH]...` | Run `test` blocks; in folders, files named `*_test.toast` |
| `toast fmt [--check] FILE...` | Fix indentation |
| `toast debug FILE` | Breakpoints, stepping, call stack, expressions |
| `toast dis FILE` | Show the bytecode |
| `toast challenge` | Eight puzzles you solve by writing Toast |
| `toast assessments ...` | List, show, update and export saved assessments |
| `toast ledger FILE` | Verify the ledger in a JSON report |
| `toast doctor` | Which external tools are installed |
| `toast fortune` | Wisdom, of a sort |

The prompt has tab completion, history and `:help`. `help()`, `help(web)` and `help(web.fetch)` explain the library.

## Modules

| Module | Contents |
|---|---|
| `security` `recon` `web` `password` `exploit` `privilege` `network` `opsec` `forensics` `stego` | Review, import and assessment tools |
| `net` `ioc` `jwt` `cvss` | IP ranges, indicator extraction and defanging, token review, CVSS 3.x base scores |
| `crypto` `binary` | Classical ciphers, encodings, hashes, HMAC, random tokens |
| `json` `csv` `re` `time` `fs` | Everyday data |
| `math` `logic` `string` | Number theory, matrices, truth tables |
| `cube` `puzzle` `pentest` | 3×3 cube model, and a fictional training lab that sends nothing |
| `ledger` | `entries()` and `verify()` |

## Editors

- **Kate and KWrite:** copy `editors/kate/toast.xml` to `~/.local/share/org.kde.syntax-highlighting/syntax/`.
- **VS Code:** copy `editors/vscode` to `~/.vscode/extensions/toast-language`.

## The backwards baker

`tnirp("!olleH")`, `secret("crumb")`, `brew("coffee")`, `crumb("...")`, `achievements()`. Not every clue is in this file.

## Limits worth knowing

- Toast is not a sandbox for hostile code. The scope and permission checks stop mistakes, not a determined attacker who controls the program. See the [security model](docs/SECURITY_MODEL.md).
- Numbers do not carry evidence; text, lists and maps do. Pass the map a number came from as `evidence`.
- The cube solver reverses a known scramble. It does not solve an unknown cube.
- `pentest` is invented training data. Never report it as a real result.

## Development

```bash
python -m pip install pytest
pytest -q
```

[Specification](docs/LANGUAGE_SPEC.md) · [Security model](docs/SECURITY_MODEL.md) · [Architecture](docs/ARCHITECTURE.md) · [Security core](docs/SECURITY_ARCHITECTURE.md) · [Changelog](CHANGELOG.md) · MIT licence
