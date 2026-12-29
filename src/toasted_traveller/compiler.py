"""Compiles the syntax tree to bytecode for the Toast VM."""
from . import nodes as N
from .errors import ParseError
from .parser import bound_names

# Opcodes. The VM's main loop handles the first group inline; the rest are methods.
OPS = """
LOAD_LOCAL CONST LOAD_GLOBAL LOAD_CELL LOAD_FREE STORE_LOCAL DECL_LOCAL STORE_CELL DECL_CELL STORE_FREE
POP DUP ADD SUB MUL EQ NE LT GT LE GE JUMP JUMP_IF_FALSE LOOP CALL RETURN INDEX FOR_NEXT STATEMENT

BINARY NEGATE INVERT NOT TRUTH TYPE_TEST JUMP_IF_TRUE JUMP_IF_NOT_NULL JUMP_IF_NULL DEFAULT
STORE_GLOBAL DEF_GLOBAL DEF_CONST MEMBER SAFE_MEMBER SLICE STORE_INDEX STORE_MEMBER DUP2
CALL_EX CALL_METHOD CALL_METHOD_EX BUILD_LIST BUILD_LIST_EX BUILD_MAP BUILD_MAP_EX BUILD_STRING
APPEND MAP_ADD ITER UNPACK MATCH NO_MATCH FUNCTION RECORD NEW_RECORD YIELD THROW
TRY END_TRY RETHROW ENTER_SCOPE LEAVE_SCOPE DECLARE IMPORT REGISTER_TEST
""".split()
globals().update({name: i for i, name in enumerate(OPS)})
JUMPS = {globals()[n] for n in ("JUMP", "JUMP_IF_FALSE", "JUMP_IF_TRUE", "JUMP_IF_NOT_NULL", "JUMP_IF_NULL", "LOOP", "TRY")}

FAST = {"+": "ADD", "-": "SUB", "*": "MUL", "==": "EQ", "!=": "NE", "<": "LT", ">": "GT", "<=": "LE", ">=": "GE"}


class Code:
    """One compiled function body, or one file's top level."""
    __slots__ = ("name", "ops", "positions", "nlocals", "local_names", "params", "required", "rest",
                 "cell_params", "simple", "is_generator", "free", "free_const", "filename")

    def __init__(self, name, filename):
        self.name, self.filename = name, filename
        self.ops, self.positions = [], []
        self.nlocals, self.local_names = 0, []
        self.params, self.required, self.rest = [], 0, False
        self.cell_params, self.simple = [], 0
        self.is_generator, self.free, self.free_const = False, [], []


class Var:
    __slots__ = ("slot", "const", "captured", "uses")

    def __init__(self, slot, const):
        self.slot, self.const, self.captured, self.uses = slot, const, False, []


class Unit:
    """What one compilation learned about module-level names; used by `toast check`."""

    def __init__(self):
        self.defined, self.constants, self.loads, self.members = set(), set(), [], []


class FunctionState:
    def __init__(self, code, parent):
        self.code, self.parent = code, parent
        self.blocks, self.variables, self.control, self.sources = [], [], [], []


class Compiler:
    def __init__(self, filename="<source>", debug=False, constants=()):
        self.filename, self.debug = filename, debug
        self.unit = Unit()
        self.known_constants = set(constants)
        self.state = None
        self.at = (1, 1)

    # --- entry points ------------------------------------------------------
    def compile(self, tree, echo=False):
        """Compile a file or REPL entry. With echo, return the last expression's value."""
        code = Code("<main>", self.filename)
        self.state = FunctionState(code, None)
        body = tree.body
        for node in body:
            self.note_definition(node)
        # Functions defined once at the top level can be called from anywhere in the file.
        names = [n.name for n in body if isinstance(n, N.Fn)]
        taken = {name for n in body if isinstance(n, N.Let) for name in bound_names(n.target)}
        hoisted = [n for n in body if isinstance(n, N.Fn) and names.count(n.name) == 1 and n.name not in taken]
        for node in hoisted:
            self.statement(node)
        rest = [n for n in body if not any(n is h for h in hoisted)]
        for i, node in enumerate(rest):
            if echo and i == len(rest) - 1 and isinstance(node, N.ExprStmt):
                self.expression(node.value)
                self.emit(RETURN)
            else:
                self.statement(node)
        self.constant(None)
        self.emit(RETURN)
        self.finish(self.state)
        return code

    def note_definition(self, node):
        if isinstance(node, (N.Fn, N.Record)):
            self.unit.defined.add(node.name)
        elif isinstance(node, N.Declare):
            self.unit.defined.update((node.name, f"{node.kind}_{node.name}", f"last_{node.kind}"))

    # --- emitting ----------------------------------------------------------
    def emit(self, op, arg=None):
        code = self.state.code
        code.ops.append((op, arg))
        code.positions.append(self.at)
        return len(code.ops) - 1

    def here(self):
        return len(self.state.code.ops)

    def patch(self, index):
        op, arg = self.state.code.ops[index]
        target = self.here()
        self.state.code.ops[index] = (op, target if arg is None else (*arg[:-1], target))

    def constant(self, value):
        self.emit(CONST, value)

    def error(self, message, node=None, hint=None):
        line, column = (node.line, node.column) if node is not None else self.at
        return ParseError(message, line, column, hint)

    # --- variables ---------------------------------------------------------
    def declare(self, name, const=False):
        state = self.state
        var = Var(state.code.nlocals, const)
        state.code.nlocals += 1
        state.code.local_names.append(name)
        state.variables.append(var)
        state.blocks[-1][name] = var
        return var

    def hidden(self):
        """A slot for a temporary; it has no Toast name."""
        state = self.state
        slot = state.code.nlocals
        state.code.nlocals += 1
        state.code.local_names.append(None)
        return slot

    def resolve(self, name, state=None):
        state = state or self.state
        for block in reversed(state.blocks):
            if name in block:
                return "local", block[name]
        if name in state.code.free:
            return "free", state.code.free.index(name)
        if state.parent is None:
            return "global", None
        kind, found = self.resolve(name, state.parent)
        if kind == "global":
            return kind, None
        if kind == "local":
            found.captured = True
            source = ("local", found.slot)
            const = found.const
        else:
            source = ("free", found)
            const = state.parent.code.free_const[found]
        # sources tells FUNCTION where to find each cell when the closure is made.
        state.code.free.append(name)
        state.code.free_const.append(const)
        state.sources.append(source)
        return "free", len(state.code.free) - 1

    def at_top(self):
        return self.state.parent is None and not self.state.blocks

    def load(self, name):
        kind, found = self.resolve(name)
        if kind == "local":
            found.uses.append(self.emit(LOAD_LOCAL, found.slot))
        elif kind == "free":
            self.emit(LOAD_FREE, found)
        else:
            self.unit.loads.append((name, *self.at))
            self.emit(LOAD_GLOBAL, name)

    def store(self, name):
        """Assign to an existing variable, leaving the value on the stack."""
        kind, found = self.resolve(name)
        const = (found.const if kind == "local" else self.state.code.free_const[found] if kind == "free"
                 else name in self.unit.constants or name in self.known_constants)
        if const:
            raise self.error(f"'{name}' is a constant and cannot be changed", hint="You cannot un-toast bread.")
        if kind == "local":
            found.uses.append(self.emit(STORE_LOCAL, found.slot))
        elif kind == "free":
            self.emit(STORE_FREE, found)
        else:
            self.unit.loads.append((name, *self.at))
            self.emit(STORE_GLOBAL, name)

    def define(self, name, const=False):
        """Create a variable from the value on top of the stack, consuming it."""
        if self.at_top():
            self.unit.defined.add(name)
            if name in self.known_constants or name in self.unit.constants:
                raise self.error(f"'{name}' is a constant and cannot be redefined", hint="You cannot un-toast bread.")
            if const:
                self.unit.constants.add(name)
            self.emit(DEF_CONST if const else DEF_GLOBAL, name)
        else:
            var = self.declare(name, const)
            var.uses.append(self.emit(DECL_LOCAL, var.slot))

    def finish(self, state):
        """Rewrite accesses to captured variables so that they go through a cell."""
        ops = state.code.ops
        rewrite = {LOAD_LOCAL: LOAD_CELL, STORE_LOCAL: STORE_CELL, DECL_LOCAL: DECL_CELL}
        for var in state.variables:
            if var.captured:
                for index in var.uses:
                    op, arg = ops[index]
                    ops[index] = (rewrite[op], arg)

    # --- statements --------------------------------------------------------
    def statement(self, node):
        self.at = (node.line, node.column)
        if self.debug and not isinstance(node, (N.Block, N.Fn, N.Record)):
            self.emit(STATEMENT, type(node).__name__.lower())
        getattr(self, "do_" + type(node).__name__)(node)

    def do_Block(self, node, value=False):
        self.state.blocks.append({})
        body = node.body
        functions = [n for n in body if isinstance(n, N.Fn)]
        names = [n.name for n in functions]
        # Local functions may refer to each other: give them all a variable up front.
        ahead = {}
        for fn in functions:
            if names.count(fn.name) == 1:
                ahead[fn.name] = self.declare(fn.name)
                ahead[fn.name].uses.append(self._emit_unset(ahead[fn.name].slot))
        for i, child in enumerate(body):
            if value and i == len(body) - 1 and isinstance(child, N.ExprStmt):
                self.expression(child.value)
                break
            if isinstance(child, N.Fn) and child.name in ahead:
                self.at = (child.line, child.column)
                self.function(child.name, child.params, child.body, True)
                var = ahead[child.name]
                var.uses.append(self.emit(STORE_LOCAL, var.slot))
                self.emit(POP)
            else:
                self.statement(child)
        else:
            if value:
                self.constant(None)
        self.state.blocks.pop()

    def _emit_unset(self, slot):
        from .values import UNSET
        self.emit(CONST, UNSET)
        return self.emit(DECL_LOCAL, slot)

    def do_ExprStmt(self, node):
        self.expression(node.value)
        self.emit(POP)

    def do_Let(self, node):
        self.expression(node.value)
        if isinstance(node.target, N.PName) and isinstance(node.value, N.Lambda) and self.state.code.ops[-1][0] == FUNCTION:
            self.state.code.ops[-1][1][0].name = node.target.name      # nicer error messages
        self.bind(node.target, node.const)

    def bind(self, target, const=False):
        """Take apart the value on top of the stack and define the pattern's names."""
        if isinstance(target, N.PName):
            if target.name is None or target.name == "_":
                self.emit(POP)
            else:
                self.at = (target.line, target.column)
                self.define(target.name, const)
            return
        names = list(bound_names(target))
        self.at = (target.line, target.column)
        slot = self.hidden()
        self.emit(DECL_LOCAL, slot)
        self.emit(UNPACK, (slot, target, len(names)))
        for name in reversed(names):
            if name == "_":
                self.emit(POP)
            else:
                self.define(name, const)

    def do_If(self, node):
        self.expression(node.test)
        no = self.emit(JUMP_IF_FALSE)
        self.statement(node.yes)
        if node.no is None:
            self.patch(no)
            return
        end = self.emit(JUMP)
        self.patch(no)
        self.statement(node.no)
        self.patch(end)

    def loop(self, body):
        """Compile a loop body; returns (continue jumps, break jumps)."""
        entry = ("loop", [], [])
        self.state.control.append(entry)
        body()
        self.state.control.pop()
        return entry[1], entry[2]

    def do_While(self, node):
        start = self.here()
        self.expression(node.test)
        end = self.emit(JUMP_IF_FALSE)
        continues, breaks = self.loop(lambda: self.do_Block(node.body))
        for jump in continues:
            self.patch(jump)
        self.at = (node.line, node.column)
        self.emit(LOOP, start)
        for jump in (end, *breaks):
            self.patch(jump)

    def do_For(self, node):
        self.iterate(node, node.names, node.iterable, lambda: self.do_Block(node.body))

    def iterate(self, node, names, iterable, body):
        self.expression(iterable)
        self.at = (node.line, node.column)
        slot = self.hidden()
        self.emit(ITER, (slot, len(names)))
        start = self.here()
        end = self.emit(FOR_NEXT, (slot, None))
        self.state.blocks.append({})
        if len(names) == 1:
            self.bind(names[0])
        else:
            holder = self.hidden()
            self.emit(DECL_LOCAL, holder)
            temps = [self.hidden() for _ in names]
            pattern = N.PList(node.line, node.column, [N.PName(node.line, node.column, "x", None)] * len(names), None)
            self.emit(UNPACK, (holder, pattern, len(names)))
            for temp in reversed(temps):
                self.emit(DECL_LOCAL, temp)
            for temp, name in zip(temps, names):
                self.emit(LOAD_LOCAL, temp)
                self.bind(name)
        continues, breaks = self.loop(body)
        self.state.blocks.pop()
        for jump in continues:
            self.patch(jump)
        self.at = (node.line, node.column)
        self.emit(LOOP, start)
        for jump in (end, *breaks):
            self.patch(jump)

    def unwind(self, stop_at_loop):
        """Leave try/within regions before jumping out of them; returns the loop, if any."""
        control = self.state.control
        saved = list(control)
        while control:
            entry = control.pop()
            if entry[0] == "loop":
                if stop_at_loop:
                    control[:] = saved
                    return entry
            elif entry[0] == "try":
                self.emit(END_TRY)
            elif entry[0] == "within":
                self.emit(LEAVE_SCOPE)
            elif entry[0] == "finally":
                self.emit(END_TRY)
                self.do_Block(entry[1])       # `control` no longer holds this entry
        control[:] = saved
        return None

    def leave_loop(self, node, word, index):
        entry = self.unwind(True)
        if entry is None:
            raise self.error(f"'{word}' used outside a loop", node)
        self.at = (node.line, node.column)
        entry[index].append(self.emit(JUMP))

    def do_Break(self, node):
        self.leave_loop(node, "break", 2)

    def do_Continue(self, node):
        self.leave_loop(node, "continue", 1)

    def do_Return(self, node):
        if node.value is None:
            self.constant(None)
        else:
            self.expression(node.value)
        self.unwind(False)
        self.at = (node.line, node.column)
        self.emit(RETURN)

    def do_Yield(self, node):
        if any(entry[0] == "within" for entry in self.state.control):
            raise self.error("'yield' cannot be used inside a 'within' block", node,
                             "The scope would leak to whoever is reading the generator.")
        if node.value is None:
            self.constant(None)
        else:
            self.expression(node.value)
        self.state.code.is_generator = True
        self.emit(YIELD)

    def do_Throw(self, node):
        self.expression(node.value)
        self.at = (node.line, node.column)
        self.emit(THROW)

    def do_Try(self, node):
        control = self.state.control
        if node.final is not None:
            control.append(("finally", node.final))
            outer = self.emit(TRY)
        if node.handler is not None:
            control.append(("try",))
            inner = self.emit(TRY)
        self.do_Block(node.body)
        if node.handler is not None:
            control.pop()
            self.emit(END_TRY)
            done = self.emit(JUMP)
            self.patch(inner)                   # the error value is on the stack
            self.state.blocks.append({})
            if node.name:
                self.define(node.name)
            else:
                self.emit(POP)
            self.do_Block(node.handler)
            self.state.blocks.pop()
            self.patch(done)
        if node.final is not None:
            control.pop()
            self.emit(END_TRY)
            self.do_Block(node.final)
            done = self.emit(JUMP)
            self.patch(outer)
            self.do_Block(node.final)
            self.emit(RETHROW)
            self.patch(done)

    def do_Within(self, node):
        self.expression(node.scope)
        self.at = (node.line, node.column)
        self.emit(ENTER_SCOPE)
        self.state.control.append(("within",))
        self.do_Block(node.body)
        self.state.control.pop()
        self.emit(LEAVE_SCOPE)

    def do_Declare(self, node):
        for _, value in node.properties:
            self.expression(value)
        self.at = (node.line, node.column)
        self.emit(DECLARE, (node.kind, node.name, tuple(k for k, _ in node.properties)))

    def do_Import(self, node):
        if not self.at_top():
            raise self.error("'import' must be at the top level of a file", node)
        self.emit(IMPORT, (node.path, tuple(node.names) if node.names is not None else None))
        if node.names is not None:
            for name in reversed(node.names):
                self.define(name)
        else:
            import re
            stem = node.alias or node.path.replace("\\", "/").rsplit("/", 1)[-1].removesuffix(".toast")
            if not re.fullmatch(r"[^\W\d]\w*", stem):
                raise self.error(f"'{stem}' is not a usable name", node, 'Choose one: import "..." as name')
            self.define(stem)

    def do_Test(self, node):
        if not self.at_top():
            raise self.error("'test' must be at the top level of a file", node)
        self.function(f"test {node.name!r}", [], node.body, True)
        self.emit(REGISTER_TEST, node.name)

    def do_Fn(self, node):
        self.function(node.name, node.params, node.body, True)
        self.define(node.name)

    def do_Record(self, node):
        params = node.params
        body = N.ListLit(node.line, node.column, [N.Name(node.line, node.column, p.name) for p in params])
        # Methods and defaults may mention the record itself, so its name must exist first.
        if not self.at_top():
            var = self.declare(node.name)
            var.uses.append(self._emit_unset(var.slot))
        self.function(node.name, params, body, False, constructor=True)
        names = []
        for method in node.methods:
            if method.name in names or any(method.name == p.name for p in params):
                raise self.error(f"'{method.name}' is defined twice in record {node.name}", method)
            names.append(method.name)
            self.function(f"{node.name}.{method.name}", method.params, method.body, True)
        self.at = (node.line, node.column)
        self.emit(RECORD, (node.name, tuple(p.name for p in params), tuple(names)))
        if self.at_top():
            self.define(node.name)
        else:
            var.uses.append(self.emit(STORE_LOCAL, var.slot))
            self.emit(POP)

    # --- functions ---------------------------------------------------------
    def function(self, name, params, body, is_block, constructor=False):
        at = self.at
        code = Code(name, self.filename)
        state = FunctionState(code, self.state)
        self.state = state
        state.blocks.append({})
        code.params = [p.name for p in params]
        code.rest = bool(params) and params[-1].rest
        code.required = sum(p.default is None and not p.rest for p in params)
        variables = [self.declare(p.name) for p in params]
        for param, var in zip(params, variables):
            if param.default is not None:
                skip = self.emit(DEFAULT, (var.slot, None))
                self.expression(param.default)
                var.uses.append(self.emit(STORE_LOCAL, var.slot))
                self.emit(POP)
                self.patch(skip)
        if is_block:
            self.do_Block(body)
            self.constant(None)
        else:
            self.expression(body)
        if constructor:
            self.emit(NEW_RECORD)
        self.emit(RETURN)
        self.finish(state)
        code.cell_params = [v.slot for v in variables if v.captured]
        code.simple = len(params) if code.required == len(params) and not code.cell_params and not code.is_generator else -1
        self.state = state.parent
        self.at = at
        # Loading a captured variable here must yield its cell, hence raw slots.
        self.emit(FUNCTION, [code, tuple(state.sources)])

    # --- expressions -------------------------------------------------------
    def expression(self, node):
        self.at = (node.line, node.column)
        getattr(self, "ex_" + type(node).__name__)(node)

    def ex_Literal(self, node):
        self.constant(node.value)

    def ex_Name(self, node):
        self.load(node.name)

    def ex_FString(self, node):
        import re
        specs = []
        for part in node.parts:
            if isinstance(part, str):
                self.constant(part)
                specs.append("")
            else:
                value, spec = part
                if re.search(r"\d{5}", spec):
                    raise self.error("That format width is too large", node)
                self.expression(value)
                specs.append(spec)
        self.at = (node.line, node.column)
        self.emit(BUILD_STRING, tuple(specs))

    def ex_ListLit(self, node):
        if any(isinstance(item, N.Spread) for item in node.items):
            self.spread_list(node.items)
            return
        for item in node.items:
            self.expression(item)
        self.emit(BUILD_LIST, len(node.items))

    def spread_list(self, items):
        flags = []
        for item in items:
            spread = isinstance(item, N.Spread)
            self.expression(item.value if spread else item)
            flags.append(spread)
        self.emit(BUILD_LIST_EX, tuple(flags))

    def ex_MapLit(self, node):
        spread = any(key is None for key, _ in node.pairs)
        for key, value in node.pairs:
            if key is not None:
                self.expression(key)
            self.expression(value)
        self.at = (node.line, node.column)
        if spread:
            self.emit(BUILD_MAP_EX, tuple(key is None for key, _ in node.pairs))
        else:
            self.emit(BUILD_MAP, len(node.pairs))

    def ex_ListComp(self, node):
        self.comprehension(node, BUILD_LIST, lambda slot: (self.expression(node.item), self.emit(APPEND, slot)))

    def ex_MapComp(self, node):
        self.comprehension(node, BUILD_MAP, lambda slot: (
            self.expression(node.key), self.expression(node.value), self.emit(MAP_ADD, slot)))

    def comprehension(self, node, build, add):
        slot = self.hidden()
        self.emit(build, 0)
        self.emit(DECL_LOCAL, slot)

        def body():
            if node.test is None:
                add(slot)
                return
            self.expression(node.test)
            skip = self.emit(JUMP_IF_FALSE)
            add(slot)
            self.patch(skip)

        # A block keeps the loop variables out of the module's globals.
        self.state.blocks.append({})
        self.iterate(node, node.names, node.iterable, body)
        self.state.blocks.pop()
        self.emit(LOAD_LOCAL, slot)

    def ex_Unary(self, node):
        self.expression(node.value)
        self.at = (node.line, node.column)
        self.emit({"NOT": NOT, "-": NEGATE, "~": INVERT}[node.op])

    def ex_Binary(self, node):
        self.expression(node.left)
        self.expression(node.right)
        self.at = (node.line, node.column)
        self.operator(node.op)

    def operator(self, op):
        if op in FAST:
            self.emit(globals()[FAST[op]])
        else:
            self.emit(BINARY, op)

    def ex_Logic(self, node):
        self.expression(node.left)
        if node.op == "??":
            done = self.emit(JUMP_IF_NOT_NULL)
            self.expression(node.right)
            self.patch(done)
            return
        # `and` and `or` always produce a boolean.
        short = self.emit(JUMP_IF_FALSE if node.op == "AND" else JUMP_IF_TRUE)
        self.expression(node.right)
        self.emit(TRUTH)
        end = self.emit(JUMP)
        self.patch(short)
        self.constant(node.op == "OR")
        self.patch(end)

    def ex_TypeTest(self, node):
        self.expression(node.value)
        self.emit(TYPE_TEST, (node.type_name, node.negate))

    def ex_Ternary(self, node):
        self.expression(node.test)
        no = self.emit(JUMP_IF_FALSE)
        self.expression(node.yes)
        end = self.emit(JUMP)
        self.patch(no)
        self.expression(node.no)
        self.patch(end)

    def ex_Lambda(self, node):
        self.function(node.name, node.params, node.body, node.is_block)

    def ex_Index(self, node):
        self.expression(node.obj)
        self.expression(node.index)
        self.at = (node.line, node.column)
        self.emit(INDEX)

    def ex_Slice(self, node):
        self.expression(node.obj)
        for part in (node.start, node.stop):
            if part is None:
                self.constant(None)
            else:
                self.expression(part)
        self.at = (node.line, node.column)
        self.emit(SLICE)

    def note_member(self, node):
        if isinstance(node.obj, N.Name) and self.resolve(node.obj.name)[0] == "global":
            self.unit.members.append((node.obj.name, node.name, node.line, node.column))

    def ex_Member(self, node):
        self.note_member(node)
        self.expression(node.obj)
        self.at = (node.line, node.column)
        self.emit(SAFE_MEMBER if node.safe else MEMBER, node.name)

    def arguments(self, args, kwargs):
        """Push arguments; returns a count for the fast path, or None if packed."""
        if kwargs or any(isinstance(a, N.Spread) for a in args):
            self.spread_list(args)
            for _, value in kwargs:
                self.expression(value)
            return None
        for arg in args:
            self.expression(arg)
        return len(args)

    def ex_Call(self, node):
        self.expression(node.fn)
        count = self.arguments(node.args, node.kwargs)
        self.at = (node.line, node.column)
        if count is None:
            self.emit(CALL_EX, tuple(k for k, _ in node.kwargs))
        else:
            self.emit(CALL, count)

    def ex_MethodCall(self, node):
        self.note_member(node)
        self.expression(node.obj)
        end = self.emit(JUMP_IF_NULL) if node.safe else None
        count = self.arguments(node.args, node.kwargs)
        self.at = (node.line, node.column)
        if count is None:
            self.emit(CALL_METHOD_EX, (node.name, tuple(k for k, _ in node.kwargs)))
        else:
            self.emit(CALL_METHOD, (node.name, count))
        if end is not None:
            self.patch(end)

    def ex_Assign(self, node):
        target, at = node.target, (node.line, node.column)
        if isinstance(target, N.ListLit):
            self.expression(node.value)
            slot = self.hidden()
            self.emit(DECL_LOCAL, slot)
            names = [N.PName(*at, "x", None)] * len(target.items)
            self.emit(UNPACK, (slot, N.PList(*at, names, None), len(names)))
            for item in reversed(target.items):
                self.store_into(item)
                self.emit(POP)
            self.emit(LOAD_LOCAL, slot)
            return
        if node.op is None:
            self.expression(node.value)
            self.store_into(target)
            return
        # Compound assignment evaluates the object and index once.
        if isinstance(target, N.Name):
            self.expression(target)
        elif isinstance(target, N.Index):
            self.expression(target.obj)
            self.expression(target.index)
            self.emit(DUP2)
            self.emit(INDEX)
        else:
            self.expression(target.obj)
            self.emit(DUP)
            self.emit(MEMBER, target.name)
        self.expression(node.value)
        self.at = (target.line, target.column)
        self.operator(node.op)
        if isinstance(target, N.Name):
            self.store(target.name)
        elif isinstance(target, N.Index):
            self.emit(STORE_INDEX, True)
        else:
            self.emit(STORE_MEMBER, (target.name, True))

    def store_into(self, target):
        """Store the value on top of the stack, leaving it there."""
        if isinstance(target, N.Name):
            self.at = (target.line, target.column)
            self.store(target.name)
            return
        self.expression(target.obj)
        if isinstance(target, N.Index):
            self.expression(target.index)
            self.at = (target.line, target.column)
            self.emit(STORE_INDEX, False)
        else:
            self.at = (target.line, target.column)
            self.emit(STORE_MEMBER, (target.name, False))

    def ex_Match(self, node):
        self.expression(node.subject)
        slot = self.hidden()
        self.emit(DECL_LOCAL, slot)
        ends = []
        for pattern, guard, body in node.arms:
            self.at = (pattern.line, pattern.column)
            self.state.blocks.append({})
            fails = [self.emit(MATCH, (slot, pattern, None))]
            for name in reversed(list(bound_names(pattern))):
                self.define(name)
            if guard is not None:
                self.expression(guard)
                fails.append(self.emit(JUMP_IF_FALSE))
            if isinstance(body, N.Block):
                self.do_Block(body, value=True)
            else:
                self.expression(body)
            ends.append(self.emit(JUMP))
            self.state.blocks.pop()
            for jump in fails:
                self.patch(jump)
        self.at = (node.line, node.column)
        self.emit(NO_MATCH, slot)
        for jump in ends:
            self.patch(jump)


def disassemble(code, depth=0):
    """Readable bytecode for `toast dis`."""
    pad = "  " * depth
    lines = [f"{pad}{code.name}({', '.join(code.params)})  [{code.nlocals} slots]"]
    children = []
    for i, ((op, arg), (line, _)) in enumerate(zip(code.ops, code.positions)):
        shown = ""
        if OPS[op] == "FUNCTION":
            children.append(arg[0])
            shown = f"<{arg[0].name}>"
        elif op in JUMPS:
            shown = f"-> {arg}"
        elif OPS[op] in ("LOAD_LOCAL", "STORE_LOCAL", "DECL_LOCAL", "LOAD_CELL", "STORE_CELL", "DECL_CELL"):
            shown = code.local_names[arg] or f"(temp {arg})"
        elif OPS[op] in ("LOAD_FREE", "STORE_FREE"):
            shown = code.free[arg]
        elif OPS[op] in ("MATCH", "UNPACK"):
            shown = f"-> {arg[-1]}" if OPS[op] == "MATCH" else str(arg[-1])
        elif arg is not None or OPS[op] == "CONST":
            shown = repr(arg)
        lines.append(f"{pad}{i:5} {line:4}  {OPS[op]:<16} {shown}".rstrip())
    for child in children:
        lines += ["", *disassemble(child, depth + 1)]
    return lines
