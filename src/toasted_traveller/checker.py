"""`toast check`: find mistakes without running the program."""
from .compiler import Compiler
from .errors import ToastedError
from .interpreter import Interpreter
from .lexer import Lexer
from .parser import Parser
from .values import Module
from .vm import nearest, suggest


def check(source, filename="<source>"):
    """Returns a list of errors, in source order."""
    try:
        tree = Parser(Lexer(source).scan()).parse()
        compiler = Compiler(filename)
        compiler.compile(tree)
    except ToastedError as error:
        return [error]
    except RecursionError:
        return [ToastedError("Source is nested too deeply")]
    unit, builtins = compiler.unit, Interpreter(output=lambda text: None).builtins
    known, problems = {*unit.defined, *builtins}, {}
    for name, line, column in unit.loads:
        if name not in known:
            problems[line, column] = ToastedError(f"Unknown name '{name}'", line, column, suggest(name, known))
    for module, name, line, column in unit.members:
        owner = builtins.get(module)
        if module not in unit.defined and isinstance(owner, Module) and name not in owner:
            problems[line, column] = ToastedError(f"Module {module} has no member '{name}'", line, column, nearest(name, owner))
    return [problems[at] for at in sorted(problems)]
