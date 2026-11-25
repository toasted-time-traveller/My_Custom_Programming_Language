# 🍞 toasted-traveller

*A tiny language for curious minds, puzzle solvers and security-minded wanderers.*

`toasted-traveller` (usually just **Toast**) is a deliberately small interpreted programming language. It borrows a little from scripting languages, a little from puzzle books, and a little from a late-night security lab. It is a toy project rather than a production language, but it has a real lexer, parser, interpreter, functions, variables, control flow, a REPL, examples and tests.

The central rule is simple: **experiment, inspect, decode, solve, repeat.**

## ✨ What's inside?

- A hand-written lexer and recursive-descent / precedence parser.
- Variables, arithmetic, comparisons, boolean logic, lists and indexing.
- `if` / `else`, `while`, functions, `return`, `break` and `continue`.
- A REPL and `.toast` script runner.
- Cipher toys: reverse decoding, ROT-N, Caesar shifts, Morse encoding, hexadecimal/binary conversion and SHA-256 hashing.
- Puzzle helpers: prime checks, factorisation and a Rubik's Cube move-sequence sanity checker.
- A **simulated-only** security lab helper with fictional port results.
- Easter eggs, hints and a deliberately backwards output function.
- A step limit to stop runaway loops.

## 🧭 Quick start

Requires Python 3.9 or newer. There are no third-party runtime dependencies.

```bash
git clone <your-repository-url>
cd toasted-traveller
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

Run the interactive shell:

```bash
toast
```

Or run one of the included adventures:

```bash
toast examples/hello.toast
toast examples/puzzle.toast
toast examples/cube.toast
toast examples/lab.toast
toast examples/easter_egg.toast
```

If you do not want to install the package, run from the repository root with:

```bash
PYTHONPATH=src python -m toasted_traveller examples/hello.toast
```

Leave the REPL with `:quit` or Ctrl-D. Type `:help` for a built-in overview.

## 🥪 First taste

```toast
# Output is hiding in plain sight.
tnirp("Hello, traveller!")
tnirp(decode("tnirp"))

let answer = 6 * 7
if answer == 42 {
    tnirp("The universe is behaving today.")
} else {
    tnirp("Back to the drawing board.")
}

fn square(n) {
    return n * n
}

tnirp(square(12))
```

### The backwards print Easter egg

There is intentionally no ordinary `print()` builtin. The output function is written as `tnirp` — `print` backwards. It is resolved by the interpreter as the output function, while `decode("tnirp")` reveals the word. A tiny language deserves at least one silly secret.

## 📚 Language guide

### Comments and statements

A `#` begins a comment and continues to the end of the line. Statements normally end at a newline; semicolons can also separate statements. Braces group statements into blocks.

```toast
# This is a comment
let name = "traveller"
let lucky = 7; let doubled = lucky * 2
tnirp(name)
```

### Values and variables

Supported values are numbers (integers and decimals), strings, booleans (`true`, `false`), `null`, and lists. Variables are introduced with `let`; an existing variable can be reassigned.

```toast
let score = 100
score = score + 25
let tools = ["logic", "patience", "tea"]
tnirp(tools[0])
```

Lists use zero-based indexing. Strings and lists support `len()`; lists can be passed to `join()`.

### Operators

| Group | Operators |
|---|---|
| Arithmetic | `+`, `-`, `*`, `/`, `%` |
| Comparison | `==`, `!=`, `<`, `>`, `<=`, `>=` |
| Boolean | `and`, `or`, `not` |
| Assignment | `=` |

Boolean `and` and `or` short-circuit. Parentheses can make complex expressions easier to read.

### Decisions and loops

```toast
let attempts = 0
while attempts < 3 {
    tnirp("Attempt " + str(attempts + 1))
    attempts = attempts + 1
}

if attempts == 3 {
    tnirp("Three cheers.")
} else {
    tnirp("Unexpected timeline.")
}
```

`break` exits the nearest loop and `continue` starts its next iteration.

### Functions

```toast
fn is_even(n) {
    return n % 2 == 0
}

if is_even(42) {
    tnirp("Even better.")
}
```

Functions use lexical scope and return `null` if no `return` is reached. Function arguments are positional.

## 🧩 Built-in toolbox

| Function | What it does |
|---|---|
| `decode(text)` / `encode(text)` | Reverses a string. The pair intentionally use the same operation. |
| `rot(text, n)` | ROT-N letter shift; punctuation and case are preserved. |
| `caesar(text, n)` | Caesar shift (same underlying operation as `rot`). |
| `hash(text)` | SHA-256 hex digest of the string form of a value. |
| `to_hex(text)` / `from_hex(hex)` | UTF-8 text to/from hexadecimal. |
| `to_binary(n)` / `from_binary(bits)` | Integer to/from binary notation. |
| `morse(text)` | Encodes letters and digits as Morse code. |
| `easter_egg(key)` / `tea()` | Secret crumb-trail response and a well-earned cuppa. |
| `is_prime(n)` | Tests whether an integer is prime. |
| `factors(n)` | Returns positive factors of a non-zero integer. |
| `cube_check(moves)` | Checks move-token spelling and adjacent inverse cancellation. |
| `cube_apply(moves)` | Alias for `cube_check`; it does not model cube state. |
| `scan_lab(target)` | Returns a canned, fictional scan report. No network traffic. |
| `port_status(port)` | Returns a canned status for a handful of demo ports. |
| `hint(topic)` | Gives a nudge for `cube`, `crypto`, `logic` or `pentest`. |
| `help()` | Returns the built-in function overview. |
| `range(start, stop[, step])` | Makes a list of integers. |
| `len`, `str`, `int`, `float`, `type` | Basic inspection and conversion. |
| `abs`, `min`, `max`, `sum`, `round`, `sqrt`, `factorial` | Maths helpers. |
| `random_int(a, b)` | Random integer in the inclusive range. |
| `join(list[, separator])`, `split(text[, separator])`, `contains(a,b)` | Small string/list helpers. |

Example cipher exercise:

```toast
let coded = "Gur synt vf va gur sbhegu sbk."
let decoded = rot(coded, 13)
tnirp(decoded)
tnirp("Fingerprint: " + hash(decoded))
```

Example cube notation exercise:

```toast
let check = cube_check("R R' U U' F2")
tnirp(check["valid"])
tnirp(check["solved_by_cancellation"])
```

**Cube limitation:** this is not a Rubik's Cube simulator or solver. It validates a small set of standard face/slice/rotation move tokens and detects immediately adjacent inverse pairs. It does not reduce all equivalent move sequences or calculate cube permutations.

## 🛡️ Security-lab boundaries

The security-themed functions are intentionally harmless demonstrations. `scan_lab()` and `port_status()` return hard-coded illustrative data; they do not open sockets, resolve hostnames, scan devices or contact the supplied target. The default address uses the documentation-only `192.0.2.0/24` range. Toast has no shell, filesystem, process-execution or network-access builtin.

This is a learning toy, not a penetration-testing framework. Keep real security testing inside systems and environments where you have explicit permission.

## 🧪 Tests

From the repository root:

```bash
python -m unittest discover -s tests -v
```

## 🗂️ Project layout

```text
toasted-traveller/
├── examples/
│   ├── hello.toast
│   ├── puzzle.toast
│   ├── cube.toast
│   └── lab.toast
├── src/toasted_traveller/
│   ├── __init__.py
│   ├── __main__.py
│   ├── cli.py
│   ├── errors.py
│   ├── interpreter.py
│   ├── lexer.py
│   └── parser.py
├── tests/test_language.py
├── LICENSE
├── pyproject.toml
└── README.md
```

## 🧱 Current limits (by design)

Toast aims to be understandable and hackable, not feature-complete. It currently has no classes, modules/imports, dictionaries as a literal syntax, file I/O, network I/O, package manager, static type system or debugger. Error messages are intentionally lightweight. The interpreter is written in Python and is best treated as a sandboxed toy for trusted source code, not as a hardened hostile-code execution environment.

## 🌱 Ideas for a future version

- A proper cube-state model and scramble/solve challenges.
- More cipher puzzles (Vigenère, substitution, frequency analysis).
- A tiny logic-gate / boolean-circuit playground.
- A puzzle scorecard and unlockable Easter eggs.
- Better source locations, tracebacks and a `--trace` mode.
- A bytecode/VM layer if the language grows beyond its cosy little beginnings.

## 📜 Licence

MIT. See [LICENSE](LICENSE).
