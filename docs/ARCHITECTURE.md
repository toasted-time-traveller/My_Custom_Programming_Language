# How Toast works

```text
source -> lexer.py -> parser.py -> nodes.py (tree) -> compiler.py (bytecode) -> vm.py
```

| File | Job |
|---|---|
| `lexer.py` | Tokens with positions. F-string placeholders are kept as source and parsed later |
| `nodes.py` | One class per kind of syntax |
| `parser.py` | Recursive descent, with precedence climbing for operators |
| `compiler.py` | Resolves names to local slots, closure cells or globals, and emits bytecode |
| `vm.py` | Runs bytecode on its own frame stack |
| `values.py` | Equality, ordering, truth, text form, evidence tracking |
| `core.py` | Built-in functions and methods |
| `native.py` | How a Python function is described to Toast |
| `interpreter.py` | Session state, declarations, imports |
| `policy.py` | Scope and permission checks |
| `ledger.py` | The evidence chain |
| `stdlib/` | Modules; `stdlib/__init__.py` is the registry |
| `security_core/` | Assessment records, storage, imports, reports |
| `repl.py` `debugger.py` `checker.py` `formatter.py` `challenges.py` `cli.py` | Tools |
| `jokes.py` | Exactly what it says |

## Decisions worth knowing

**The scope lives on the call frame.** A new frame takes its caller's scope, so leaving a block by `return`, `break` or an error drops the authority without any clean-up code. A generator takes its reader's scope each time it resumes, including in its saved error handlers. This is why `yield` inside `within` is a compile error.

**Captured variables become cells after the fact.** The compiler records every access to a local variable, and when a function is finished it rewrites those belonging to captured variables. Uncaptured variables stay fast.

**`finally` is compiled more than once**, at each way out of the block: normal end, error, `return`, `break` and `continue`.

**Evidence travels by subclass.** Tool results are copied into `str`, `list` and `dict` subclasses with an `origin`. Finding the evidence behind a value walks it and collects the origins, so filtered and rebuilt lists keep theirs. Python cannot subclass `bool`, and numbers are not tracked.

**Constants stand for variables in the VM loop.** Opcodes are default arguments of `_run` because local lookups are the fastest Python has.

## Adding a function

Write it in a `stdlib/` module and register it in `stdlib/__init__.py`. If it touches the network, add it to `LIVE`, take the VM as its first argument, call `vm.policy.resolve()` or `check_network()` for everything it contacts, connect to the address that returns, and call `spend()` first. If its result is evidence, add it to `SOURCES`.
