"""The interactive prompt."""
import os
import re
from pathlib import Path

from . import __version__, jokes
from .compiler import disassemble
from .errors import ExitProgram, LexError, ToastedError
from .interpreter import Interpreter
from .lexer import Lexer
from .parser import Parser
from .values import Module, pretty

HELP = """:help      this list
:vars      your variables
:load F    run a file in this session
:dis EXPR  show bytecode
:findings  findings logged so far
:ledger    evidence ledger
:trace     toggle the execution trace
:journal   journal entries
:achievements  discoveries
:fortune   wisdom, of a sort
:reset     fresh session
:quit      leave (also :q)"""


def open_brackets(source):
    """Unclosed bracket count, ignoring brackets in strings and comments."""
    try:
        kinds = [t.kind for t in Lexer(source).scan()]
    except LexError as error:
        return 1 if source.count('"""') % 2 and "Unterminated" in str(error) else 0
    return sum(k in ("{", "(", "[") for k in kinds) - sum(k in ("}", ")", "]") for k in kinds)


def set_up_readline(vm_holder):
    try:
        import readline
    except ImportError:
        return
    home = Path(os.environ.get("TOAST_HOME", Path.home() / ".toast")).expanduser()

    def options(text):
        vm = vm_holder[0]
        match = re.match(r"(\w+)\.(\w*)$", text)
        if match:
            value = vm.globals.values.get(match[1], vm.builtins.get(match[1]))
            names = list(value) if isinstance(value, Module) else list(vm.method_table(value))
            return [f"{match[1]}.{n}" for n in names if n.startswith(match[2])]
        from .lexer import KEYWORDS
        return sorted(n for n in {*vm.globals.values, *vm.builtins, *KEYWORDS} if n.startswith(text))

    def complete(text, state):
        found = options(text)
        return found[state] if state < len(found) else None

    readline.set_completer_delims(" \t\n()[]{},;+-*/%=<>|&^~:")
    readline.set_completer(complete)
    readline.parse_and_bind("tab: complete")
    try:
        home.mkdir(parents=True, exist_ok=True)
        history = home / "history"
        if history.exists():
            readline.read_history_file(history)
        import atexit
        readline.set_history_length(1000)
        # A line that seals a literal secret should not be written to disk.
        def save():
            for i in range(readline.get_current_history_length(), 0, -1):
                if "seal(" in (readline.get_history_item(i) or ""):
                    readline.remove_history_item(i - 1)
            readline.write_history_file(history)
        atexit.register(save)
    except OSError:
        pass


def repl(make=Interpreter):
    holder = [make()]
    set_up_readline(holder)
    print(f"Toasted Traveller {__version__}. {jokes.greeting()}" if not jokes.quiet() else f"Toasted Traveller {__version__}")
    print("Type :help for commands, :quit to leave. Blocks can span lines.")
    buffer = []
    while True:
        vm = holder[0]
        try:
            line = input("  ...  " if buffer else "toast> ")
        except EOFError:
            print()
            return 0
        except KeyboardInterrupt:
            buffer = []
            print()
            continue
        if not buffer and line.strip().startswith(":"):
            if line.strip() in (":quit", ":q"):
                return 0
            command(holder, line.strip(), make)
            continue
        buffer.append(line)
        source = "\n".join(buffer)
        if open_brackets(source) > 0:
            continue
        buffer = []
        try:
            value = vm.run_source(source, "<repl>", echo=True)
            if value is not None:
                print(value if isinstance(value, str) and "\n" in value else pretty(value))
                vm.globals.values["_"] = value
        except ToastedError as error:
            print(jokes.render(error, getattr(error, "source", None) or source, "<repl>"))
        except ExitProgram as leaving:
            return leaving.code
        except KeyboardInterrupt:
            print("Stopped.")


def command(holder, line, make):
    vm = holder[0]
    name, _, rest = line.partition(" ")
    if name == ":vars":
        rows = [f"{k} = {pretty(v)}" for k, v in vm.globals.values.items() if k != "_"]
        print("\n".join(rows) or "(nothing yet)")
    elif name == ":trace":
        vm.trace = not vm.trace
        print(f"Trace {'on' if vm.trace else 'off'}.")
    elif name == ":journal":
        print("\n".join(vm.journal) or "(empty journal)")
    elif name == ":achievements":
        print(", ".join(sorted(vm.achievements)) or "(none yet)")
    elif name == ":findings":
        print("\n".join(f"{f['severity'].upper():9} {f['title']}" for f in vm.findings) or "(none yet)")
    elif name == ":ledger":
        print("\n".join(f"{e['id']:5} {e['tool']:22} {e['outcome']}" for e in vm.ledger.entries) or "(empty)")
    elif name == ":fortune":
        print(jokes.fortune())
    elif name == ":reset":
        holder[0] = make()
        print("Fresh session. Crumbs swept.")
    elif name == ":dis" and rest:
        try:
            print("\n".join(disassemble(vm.compile(Parser(Lexer(rest).scan()).parse(), echo=True))))
        except ToastedError as error:
            print(jokes.render(error, rest, "<repl>"))
    elif name == ":load" and rest:
        try:
            source = Path(rest).expanduser().read_text(encoding="utf-8")
            vm.run_source(source, rest)
        except (OSError, UnicodeDecodeError) as error:
            print(f"Cannot read {rest}: {getattr(error, 'strerror', None) or error}")
        except ToastedError as error:
            print(jokes.render(error, source, rest))
    else:
        print(HELP)
