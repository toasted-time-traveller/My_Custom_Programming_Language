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

The test suite covers tokenisation, parsing, scope and functions, control flow, type rules, crypto helpers, cube move/state invariants, safe simulated labs and the backwards-print Easter egg.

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
