"""`toast debug`: step through a program, look around, set breakpoints."""
from .errors import ExitProgram, ToastedError
from .lexer import Lexer
from .parser import Parser
from .values import UNSET, Cell, pretty
from .vm import Globals

HELP = """step (s)       run to the next statement, entering calls
next (n)       run to the next statement in this function
out (o)        run until this function returns
continue (c)   run to the next breakpoint
break LINE (b) set or clear a breakpoint
print EXPR (p) evaluate an expression here
vars (v)       show local variables
where (w)      show the call stack
list (l)       show the source around this line
quit (q)       stop the program"""


class Debugger:
    def __init__(self, source, filename, reader=input, output=print):
        self.lines, self.filename, self.reader, self.output = source.split("\n"), filename, reader, output
        self.breakpoints, self.mode, self.depth, self.last = set(), "step", 0, "step"

    def hook(self, vm, frame, kind, line, column):
        depth, here = len(vm.frames), frame.code.filename == self.filename
        stop = (self.mode == "step" or (self.mode == "next" and depth <= self.depth)
                or (self.mode == "out" and depth < self.depth) or (here and line in self.breakpoints))
        if not stop:
            return
        self.output(f"{frame.code.name}, {frame.code.filename}:{line}")
        self.show(line, line)
        while True:
            try:
                typed = self.reader("(toast debug) ").strip()
            except EOFError:
                raise ExitProgram(0) from None
            command, _, rest = (typed or self.last).partition(" ")
            self.last = typed or self.last
            if command in ("s", "step", "n", "next", "o", "out", "c", "continue"):
                self.mode = {"s": "step", "n": "next", "o": "out", "c": "continue"}[command[0]]
                self.depth = depth
                return
            self.command(vm, frame, command, rest.strip(), line)

    def show(self, first, last, mark=None):
        for n in range(max(1, first), min(len(self.lines), last) + 1):
            flag = "*" if n in self.breakpoints else ">" if n == mark else " "
            self.output(f"{flag}{n:>4} | {self.lines[n - 1]}")

    def command(self, vm, frame, command, rest, line):
        if command in ("q", "quit"):
            raise ExitProgram(0)
        if command in ("b", "break"):
            if not rest.isdigit() or not 1 <= int(rest) <= len(self.lines):
                self.output("Usage: break LINE")
                return
            self.breakpoints ^= {int(rest)}
            self.output(f"Breakpoints: {', '.join(map(str, sorted(self.breakpoints))) or 'none'}")
        elif command in ("l", "list"):
            self.show(line - 5, line + 5, line)
        elif command in ("w", "where"):
            for f in vm.frames:
                self.output(f"  {f.code.name}, {f.code.filename}:{f.code.positions[max(0, f.ip - 1)][0]}")
        elif command in ("v", "vars"):
            found = self.variables(frame) or frame.globals.values
            for name, value in found.items():
                self.output(f"  {name} = {pretty(value)}")
        elif command in ("p", "print") and rest:
            self.evaluate(vm, frame, rest)
        else:
            self.output(HELP)

    @staticmethod
    def variables(frame):
        out = {}
        for name, value in [*zip(frame.code.free, frame.cells), *zip(frame.code.local_names, frame.locals)]:
            value = value.value if isinstance(value, Cell) else value
            if name and value is not UNSET:
                out[name] = value
        return out

    def evaluate(self, vm, frame, text):
        """Evaluate against a copy of the visible names, with the program's own scope."""
        space = Globals(vm.builtins)
        space.values = {**frame.globals.values, **self.variables(frame)}
        hook, vm.hook = vm.hook, None
        try:
            self.output(pretty(vm.run_code(vm.compile(Parser(Lexer(text).scan()).parse(), "<debug>", space, echo=True), space)))
        except ToastedError as error:
            self.output(f"  {error.message}")
        finally:
            vm.hook = hook


def debug(source, filename, vm, reader=input, output=print):
    debugger = Debugger(source, filename, reader, output)
    vm.debug, vm.hook = True, debugger.hook
    output("Stopped before the first statement. Type help for commands; Enter repeats the last one.")
    return vm.run_source(source, filename)
