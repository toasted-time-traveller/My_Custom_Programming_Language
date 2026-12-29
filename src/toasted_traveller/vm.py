"""The Toast virtual machine.

Toast calls use the VM's own frame stack rather than Python's, so recursion depth is a
Toast limit, generators are just suspended frames, and leaving a scope or a `try` cannot
be forgotten: both live on the frame.
"""
import math
import operator

from . import compiler as C
from . import nodes as N
from .errors import ExitProgram, RuntimeErrorTT, ToastedError
from .native import Native, expected
from .values import (MAX_BITS, MAX_ITEMS, UNSET, BoundMethod, Cell, Function, Generator, Instance, Module,
                     RecordType, Sealed, TracedStr, compare, contains, describe, equal,
                     has_type, is_number, origins, stringify, traced, truthy)

MAX_DEPTH = 10_000
DONE = object()


class Frame:
    __slots__ = ("code", "ops", "ip", "stack", "locals", "cells", "globals", "handlers", "scope", "fn")

    def __init__(self, code, locals_, cells, globals_, scope, fn=None):
        self.code, self.ops, self.ip, self.stack = code, code.ops, 0, []
        self.locals, self.cells, self.globals, self.scope, self.fn = locals_, cells, globals_, scope, fn
        self.handlers = []


class Globals:
    """One file's top-level names. Unknown names fall back to the built-ins."""

    def __init__(self, builtins, name="<main>"):
        self.values, self.constants, self.builtins, self.name = {}, set(), builtins, name

    def get(self, name):
        if name in self.values:
            return self.values[name]
        if name in self.builtins:
            return self.builtins[name]
        raise RuntimeErrorTT(f"Unknown name '{name}'", "name", hint=suggest(name, [*self.values, *self.builtins]))


def suggest(name, options):
    import difflib
    special = {"True": "true", "False": "false", "None": "null", "nil": "null", "undefined": "null",
               "println": "print", "echo": "print", "append": "push", "len()": "len"}
    if name in special:
        return f"Did you mean '{special[name]}'?"
    close = difflib.get_close_matches(str(name), [str(o) for o in options], 1, 0.7)
    return f"Did you mean '{close[0]}'?" if close else None


def nearest(name, options):
    hint = suggest(name, options)
    shown = [str(o) for o in options]
    return hint or (f"Available: {', '.join(shown[:12])}{'…' if len(shown) > 12 else ''}" if shown else None)


class VM:
    def __init__(self, max_steps):
        self.max_steps, self.steps = max_steps, 0
        self.frames = []
        self.builtins = {}
        self.methods = {}             # type name -> {method name: Native}
        self.globals = Globals(self.builtins)
        self.hook = None              # called before each statement in debug code
        self.returning_from_yield = False

    # --- running -----------------------------------------------------------
    @property
    def scope(self):
        return self.frames[-1].scope if self.frames else None

    def run_code(self, code, globals_):
        """Run a compiled file and return its value."""
        return self._run(Frame(code, [UNSET] * code.nlocals, (), globals_, self.scope))

    def tick(self, amount=1):
        self.steps += amount
        if self.max_steps and self.steps > self.max_steps:
            raise RuntimeErrorTT("Execution limit reached; possible infinite loop.", "limit", fatal=True,
                                 hint=f"The limit is {self.max_steps:,} steps. Raise it with --max-steps, or 0 for none.")

    def call(self, fn, *args):
        """Call any Toast function from Python."""
        result = self.begin_call(fn, list(args), None)
        return self._run(result) if type(result) is Frame else result

    def resume(self, generator):
        if generator.done:
            raise StopIteration
        if generator.running:
            raise RuntimeErrorTT(f"Generator {generator.name} is already running")
        generator.running = True
        # A generator runs with its reader's authority, never with that of its creator.
        # Handlers saved a scope too; no `yield` sits inside a `within`, so all are alike.
        frame, scope = generator.frame, self.scope
        frame.scope = scope
        frame.handlers = [(ip, height, scope) for ip, height, _ in frame.handlers]
        try:
            value = self._run(generator.frame)
        except BaseException:
            generator.done = True
            raise
        finally:
            generator.running = False
        if self.returning_from_yield:
            self.returning_from_yield = False
            return value
        generator.done = True
        raise StopIteration

    def _run(self, entry,
             LOAD_LOCAL=C.LOAD_LOCAL, CONST=C.CONST, LOAD_GLOBAL=C.LOAD_GLOBAL, LOAD_CELL=C.LOAD_CELL,
             LOAD_FREE=C.LOAD_FREE, STORE_LOCAL=C.STORE_LOCAL, DECL_LOCAL=C.DECL_LOCAL, POP=C.POP, ADD=C.ADD,
             SUB=C.SUB, MUL=C.MUL, EQ=C.EQ, LT=C.LT, GT=C.GT, LE=C.LE, GE=C.GE, NE=C.NE, JUMP=C.JUMP,
             JUMP_IF_FALSE=C.JUMP_IF_FALSE, LOOP=C.LOOP, CALL=C.CALL, RETURN=C.RETURN, INDEX=C.INDEX,
             FOR_NEXT=C.FOR_NEXT, YIELD=C.YIELD, FunctionType=Function, unset=UNSET):
        frames = self.frames
        base = len(frames)
        if base > MAX_DEPTH:
            raise self.too_deep()
        frames.append(entry)
        handlers = self.handlers
        limit = self.max_steps or math.inf
        while True:
            frame = frames[-1]
            ops, stack, local, ip = frame.ops, frame.stack, frame.locals, frame.ip
            try:
                while True:
                    op, arg = ops[ip]
                    ip += 1
                    if op == LOAD_LOCAL:
                        value = local[arg]
                        if value is unset:
                            raise self.unset_error(frame.code.local_names[arg])
                        stack.append(value)
                    elif op == CONST:
                        stack.append(arg)
                    elif op == LOAD_GLOBAL:
                        value = frame.globals.values.get(arg, unset)
                        if value is unset:
                            value = self.builtins.get(arg, unset)
                            if value is unset:
                                value = frame.globals.get(arg)      # raises, with a suggestion
                        stack.append(value)
                    elif op == CALL:
                        fn = stack[-arg - 1]
                        frame.ip = ip
                        if type(fn) is FunctionType and fn.code.simple == arg:
                            self.steps += 1
                            if self.steps > limit:
                                self.tick(0)
                            if len(frames) > MAX_DEPTH:
                                raise self.too_deep()
                            code = fn.code
                            if arg:
                                args = stack[-arg:]
                                del stack[-arg - 1:]
                            else:
                                args = []
                                stack.pop()
                            args += [unset] * (code.nlocals - arg)
                            frame = Frame(code, args, fn.cells, fn.globals, frame.scope, fn)
                            frames.append(frame)
                            ops, stack, local, ip = frame.ops, frame.stack, args, 0
                        else:
                            args = stack[-arg:] if arg else []
                            del stack[-arg - 1:]
                            value = self.begin_call(fn, args, None)
                            if type(value) is Frame:
                                frames.append(value)
                                frame = value
                                ops, stack, local, ip = frame.ops, frame.stack, frame.locals, 0
                            else:
                                stack.append(value)
                    elif op == JUMP_IF_FALSE:
                        value = stack.pop()
                        if value is False or (value is not True and not truthy(value)):
                            ip = arg
                    elif op == LT:
                        b = stack.pop()
                        a = stack[-1]
                        stack[-1] = a < b if type(a) is int and type(b) is int else compare(a, b) < 0
                    elif op == ADD:
                        b = stack.pop()
                        a = stack[-1]
                        stack[-1] = a + b if type(a) is int and type(b) is int else self.add(a, b)
                    elif op == SUB:
                        b = stack.pop()
                        a = stack[-1]
                        stack[-1] = a - b if type(a) is int and type(b) is int else self.binary("-", a, b)
                    elif op == RETURN:
                        value = stack.pop()
                        frames.pop()
                        if len(frames) == base:
                            return value
                        frame = frames[-1]
                        ops, stack, local, ip = frame.ops, frame.stack, frame.locals, frame.ip
                        stack.append(value)
                    elif op == POP:
                        stack.pop()
                    elif op == STORE_LOCAL:
                        local[arg] = stack[-1]
                    elif op == DECL_LOCAL:
                        local[arg] = stack.pop()
                    elif op == EQ:
                        b = stack.pop()
                        stack[-1] = equal(stack[-1], b)
                    elif op == JUMP:
                        ip = arg
                    elif op == LOOP:
                        self.steps += 1
                        if self.steps > limit:
                            self.tick(0)
                        ip = arg
                    elif op == FOR_NEXT:
                        frame.ip = ip
                        value = next(local[arg[0]], DONE)
                        if value is DONE:
                            ip = arg[1]
                        else:
                            stack.append(value)
                    elif op == INDEX:
                        b = stack.pop()
                        stack[-1] = self.index(stack[-1], b)
                    elif op == LOAD_FREE:
                        value = frame.cells[arg].value
                        if value is unset:
                            raise self.unset_error(frame.code.free[arg])
                        stack.append(value)
                    elif op == LOAD_CELL:
                        value = local[arg].value
                        if value is unset:
                            raise self.unset_error(frame.code.local_names[arg])
                        stack.append(value)
                    elif op == GT:
                        b = stack.pop()
                        stack[-1] = compare(stack[-1], b) > 0
                    elif op == LE:
                        b = stack.pop()
                        stack[-1] = compare(stack[-1], b) <= 0
                    elif op == GE:
                        b = stack.pop()
                        stack[-1] = compare(stack[-1], b) >= 0
                    elif op == NE:
                        b = stack.pop()
                        stack[-1] = not equal(stack[-1], b)
                    elif op == MUL:
                        b = stack.pop()
                        stack[-1] = self.binary("*", stack[-1], b)
                    elif op == YIELD:
                        frame.ip = ip
                        value = stack.pop()
                        frames.pop()
                        self.returning_from_yield = True
                        return value
                    else:
                        frame.ip = ip
                        value = handlers[op](self, frame, stack, arg)
                        if value is not None:
                            frames.append(value)
                            frame = value
                            ops, stack, local, ip = frame.ops, frame.stack, frame.locals, 0
                        else:
                            ip = frame.ip
            except ToastedError as error:
                frame.ip = ip
                self.unwind(error, base)
            except RecursionError:
                frame.ip = ip
                self.unwind(self.too_deep(), base)
            except (OverflowError, ZeroDivisionError) as error:
                frame.ip = ip
                text = "Division by zero" if isinstance(error, ZeroDivisionError) else "That number is too large"
                self.unwind(RuntimeErrorTT(text, "math"), base)
            except MemoryError:
                frame.ip = ip
                self.unwind(RuntimeErrorTT("Out of memory", "limit", fatal=True), base)
            except BaseException:
                del frames[base:]
                raise

    def unwind(self, error, base):
        """Move execution to the nearest handler above `base`, or raise."""
        frames = self.frames
        frame = frames[-1]
        if not isinstance(error, RuntimeErrorTT):            # e.g. a syntax error in an import
            del frames[base:]
            raise error
        error.locate(*frame.code.positions[max(0, frame.ip - 1)])
        if not error.trace:
            error.filename = getattr(error, "filename", frame.code.filename)
            error.trace = [(f.code.name, f.code.filename, f.code.positions[max(0, f.ip - 1)][0]) for f in frames[-40:]]
        if not error.fatal:
            while len(frames) > base:
                frame = frames[-1]
                if frame.handlers:
                    frame.ip, height, frame.scope = frame.handlers.pop()
                    del frame.stack[height:]
                    frame.stack.append(self.error_value(error))
                    return
                frames.pop()
        del frames[base:]
        raise error

    @staticmethod
    def error_value(error):
        if isinstance(error.value, dict) and error.value.get("kind") and "message" in error.value:
            value = error.value
        else:
            value = {"kind": error.kind, "message": error.message, "value": error.value}
        value.setdefault("line", error.line)
        value.setdefault("column", error.column)
        return value

    @staticmethod
    def too_deep():
        return RuntimeErrorTT("Call stack too deep; possible runaway recursion.", "limit",
                              hint="A recursive function needs a case that stops.")

    @staticmethod
    def unset_error(name):
        return RuntimeErrorTT(f"'{name}' is used before it is defined", "name")

    # --- calls -------------------------------------------------------------
    def begin_call(self, fn, args, kwargs):
        """Returns a Frame to run, or the finished result."""
        kind = type(fn)
        if kind is Native:
            return self.call_native(fn, args, kwargs)
        if kind is Function:
            self.tick()
            if len(self.frames) > MAX_DEPTH:
                raise self.too_deep()
            code = fn.code
            locals_ = self.arrange(fn, args, kwargs)
            for slot in code.cell_params:
                locals_[slot] = Cell(locals_[slot])
            frame = Frame(code, locals_, fn.cells, fn.globals, self.scope, fn)
            return Generator(self, frame, fn.name) if code.is_generator else frame
        if kind is BoundMethod:
            return self.begin_call(fn.fn, [fn.receiver, *args], kwargs)
        if kind is RecordType:
            return self.begin_call(fn.constructor, args, kwargs)
        raise RuntimeErrorTT(f"{describe(fn).capitalize()} cannot be called", "type")

    def arrange(self, fn, args, kwargs):
        code = fn.code
        params = code.params
        count = len(params) - code.rest
        given = len(args)
        if given > count and not code.rest:
            raise self.arity_error(fn, given)
        locals_ = args[:count] + [UNSET] * (code.nlocals - min(given, count))
        if code.rest:
            locals_[count] = args[count:]
        for name, value in (kwargs or {}).items():
            if name not in params[:count]:
                raise RuntimeErrorTT(f"{fn.name} has no parameter '{name}'", "type", hint=nearest(name, params))
            slot = params.index(name)
            if locals_[slot] is not UNSET:
                raise RuntimeErrorTT(f"{fn.name} received '{name}' twice", "type")
            locals_[slot] = value
        for i in range(code.required):
            if locals_[i] is UNSET:
                raise self.arity_error(fn, given) if not kwargs else RuntimeErrorTT(f"{fn.name} needs a value for '{params[i]}'", "type")
        return locals_

    @staticmethod
    def arity_error(fn, given):
        code = fn.code
        method = code.params[:1] == ["self"]
        high = None if code.rest else len(code.params) - method
        return RuntimeErrorTT(f"{fn.name} expects {expected(code.required - method, high)}, got {given - method}", "type",
                              hint=f"Its parameters are: {', '.join(code.params[method:]) or 'none'}")

    def call_native(self, fn, args, kwargs=None):
        self.tick()
        if len(args) + len(kwargs or ()) < fn.low or (fn.high is not None and len(args) > fn.high):
            raise RuntimeErrorTT(f"{fn.name} expects {expected(fn.low, fn.high)}, got {len(args) + len(kwargs or ())}", "type",
                                 hint=f"Usage: {fn.signature()}")
        for name in kwargs or ():
            if name not in fn.names:
                raise RuntimeErrorTT(f"{fn.name} has no parameter '{name}'", "type", hint=nearest(name, fn.names))
        if not fn.sealed and any(type(a) is Sealed for a in (*args, *(kwargs or {}).values())):
            raise RuntimeErrorTT(f"{fn.name} was given a sealed value", "sealed",
                                 hint="Call .reveal() if you really mean to expose it.")
        if fn.live:
            try:
                self.policy.require_live(self, fn.name)
                return self._run_native(fn, args, kwargs)
            except RuntimeErrorTT as error:       # refusals and failures belong on the record too
                self.ledger.capture(self, fn, args, kwargs, {"error": error.message, "kind": error.kind})
                raise
        return self._run_native(fn, args, kwargs)

    def _run_native(self, fn, args, kwargs):
        try:
            result = fn.fn(self, *args, **(kwargs or {})) if fn.vm else fn.fn(*args, **(kwargs or {}))
        except (ToastedError, RecursionError, ExitProgram, MemoryError, BrokenPipeError):
            raise
        except (TypeError, AttributeError) as error:
            given = ", ".join(describe(a) for a in args) or "nothing"
            raise RuntimeErrorTT(f"{fn.name} cannot work with {given}", "type", hint=f"Usage: {fn.signature()}") from error
        except KeyError as error:
            raise RuntimeErrorTT(f"{fn.name}: {error.args[0] if error.args else 'missing key'}", "key") from error
        except OSError as error:
            raise RuntimeErrorTT(f"{fn.name}: {error.strerror or error}", "io") from error
        except (ValueError, ArithmeticError) as error:
            kind = "security" if type(error).__name__ in ("SecurityError", "SecurityModelError", "ReconError") else "value"
            raise RuntimeErrorTT(f"{fn.name}: {error}", kind) from error
        except Exception as error:
            raise RuntimeErrorTT(f"{fn.name}: {type(error).__name__}: {error}", "runtime") from error
        if fn.source:
            return self.ledger.capture(self, fn, args, kwargs, result)
        if fn.derive:
            sources = frozenset().union(*(origins(a) for a in args if isinstance(a, (str, list, dict, Instance))))
            if sources:
                return traced(result, sources)
        return result

    def iterate(self, value):
        """A Python iterator over any Toast value that `for` accepts."""
        if isinstance(value, Generator):
            return value
        if isinstance(value, Module) or not isinstance(value, (list, dict, str)):
            raise RuntimeErrorTT(f"Cannot loop over {describe(value)}", "type",
                                 hint=f"Use 0..{value} to count." if type(value) is int and value > 0 else None)
        return iter(list(value) if isinstance(value, dict) else value)

    def items(self, value):
        """Like iterate, but as a list, charging the step budget for its length."""
        if isinstance(value, Generator):
            out = []
            for item in value:
                out.append(item)
                if len(out) > MAX_ITEMS:
                    raise RuntimeErrorTT("That generator produced too many items", "limit")
            return out
        out = list(self.iterate(value))
        self.tick(len(out) // 64)
        return out

    # --- operators ---------------------------------------------------------
    @staticmethod
    def add(a, b):
        if isinstance(a, str) and isinstance(b, str):
            if len(a) + len(b) > MAX_ITEMS:
                raise RuntimeErrorTT("That string would be too long", "limit")
            if type(a) is TracedStr or type(b) is TracedStr:
                return traced(str(a) + str(b), getattr(a, "origin", frozenset()) | getattr(b, "origin", frozenset()))
            return a + b
        if is_number(a) and is_number(b):
            return a + b
        if isinstance(a, list) and isinstance(b, list):
            if len(a) + len(b) > MAX_ITEMS:
                raise RuntimeErrorTT("That list would be too long", "limit")
            return [*a, *b]
        hint = 'Use an f-string: f"total: {n}", or str(value).' if isinstance(a, str) or isinstance(b, str) else None
        raise RuntimeErrorTT(f"+ expects two numbers, two strings or two lists, got {describe(a)} and {describe(b)}", "type", hint=hint)

    NUMERIC = {"-": operator.sub, "/": operator.truediv, "%": operator.mod, "//": operator.floordiv}
    BITWISE = {"&": operator.and_, "|": operator.or_, "^": operator.xor}

    def binary(self, op, a, b):
        if op == "IN":
            return contains(b, a)
        if op == "..":
            if type(a) is not int or type(b) is not int:
                raise RuntimeErrorTT(f"'..' needs two whole numbers, got {describe(a)} and {describe(b)}", "type")
            if b - a > 5_000_000:
                raise RuntimeErrorTT("That range is longer than 5,000,000 items", "limit")
            return list(range(a, b + 1))
        if op == "*" and is_number(b) and isinstance(a, (str, list)):
            if type(b) is not int or b < 0:
                raise RuntimeErrorTT("Repeating needs a whole number that is not negative", "type")
            if len(a) * b > MAX_ITEMS:
                raise RuntimeErrorTT("That would be too long", "limit")
            return a * b
        if not (is_number(a) and is_number(b)):
            raise RuntimeErrorTT(f"{op} expects numbers, got {describe(a)} and {describe(b)}", "type")
        if op == "*":
            if type(a) is int and type(b) is int and a.bit_length() + b.bit_length() > MAX_BITS:
                raise RuntimeErrorTT("That number would be too large", "limit")
            return a * b
        if op in self.NUMERIC:
            return self.NUMERIC[op](a, b)
        if op == "**":
            if type(a) is int and type(b) is int and b > 0 and a.bit_length() * b > MAX_BITS:
                raise RuntimeErrorTT("That number would be too large", "limit")
            result = a ** b
            if isinstance(result, complex):
                raise RuntimeErrorTT("That power is not a real number", "math")
            return result
        if type(a) is not int or type(b) is not int:
            raise RuntimeErrorTT(f"{op} expects whole numbers", "type")
        if op in self.BITWISE:
            return self.BITWISE[op](a, b)
        if b < 0:
            raise RuntimeErrorTT("Cannot shift by a negative amount", "math")
        if op == "<<":
            if a.bit_length() + b > MAX_BITS:
                raise RuntimeErrorTT("That number would be too large", "limit")
            return a << b
        return a >> b

    @staticmethod
    def position(value):
        if type(value) is not int:
            raise RuntimeErrorTT(f"An index must be a whole number, got {describe(value)}", "index")
        return value

    def index(self, obj, key):
        if isinstance(obj, dict):
            if isinstance(key, bool) or not isinstance(key, (str, int, float)):
                raise RuntimeErrorTT(f"Map keys are strings or numbers, not {describe(key)}", "key")
            try:
                return obj[key]
            except KeyError:
                where = f"Module {obj.name} has" if isinstance(obj, Module) else "The map has"
                raise RuntimeErrorTT(f"{where} no key {stringify(key, True)}", "key", hint=nearest(key, obj)) from None
        if isinstance(obj, (list, str)):
            at = self.position(key)
            try:
                value = obj[at]
            except IndexError:
                raise RuntimeErrorTT(f"Index {at} is outside this {'string' if isinstance(obj, str) else 'list'} of {len(obj)}", "index") from None
            return traced(value, obj.origin) if type(obj) is TracedStr else value
        raise RuntimeErrorTT(f"Cannot index {describe(obj)}", "type")

    def member(self, obj, name):
        if isinstance(obj, Instance):
            if name in obj.fields:
                return obj.fields[name]
            if name in obj.type.methods:
                return BoundMethod(obj, obj.type.methods[name], name)
            raise RuntimeErrorTT(f"{obj.type.name} has no property '{name}'", "key",
                                 hint=nearest(name, [*obj.fields, *obj.type.methods]))
        if isinstance(obj, dict):
            if name in obj:
                return obj[name]
            if isinstance(obj, Module):
                raise RuntimeErrorTT(f"Module {obj.name} has no member '{name}'", "name", hint=nearest(name, obj))
            hint = f"Call it: .{name}()" if name in self.methods["map"] else nearest(name, obj)
            raise RuntimeErrorTT(f"The map has no key '{name}'", "key", hint=hint)
        method = self.find_method(obj, name)
        if method is not None:
            return BoundMethod(obj, method, name)
        raise RuntimeErrorTT(f"{describe(obj).capitalize()} has no property '{name}'", "type",
                             hint=nearest(name, self.method_table(obj)))

    def method_table(self, obj):
        if isinstance(obj, str):
            return self.methods["string"]
        if isinstance(obj, list):
            return self.methods["list"]
        if isinstance(obj, dict):
            return {} if isinstance(obj, Module) else self.methods["map"]
        if isinstance(obj, Generator):
            return self.methods["generator"]
        if isinstance(obj, Sealed):
            return self.methods["sealed"]
        return self.methods["number"] if is_number(obj) else {}

    def find_method(self, obj, name):
        return self.method_table(obj).get(name)

    def begin_method(self, obj, name, args, kwargs):
        # On maps, methods win over keys, so data cannot replace `keys()` or `get()`.
        method = self.method_table(obj).get(name)
        if method is not None:
            return self.begin_call(method, [obj, *args], kwargs)
        if isinstance(obj, Instance) and name not in obj.fields and name in obj.type.methods:
            return self.begin_call(obj.type.methods[name], [obj, *args], kwargs)
        try:
            fn = self.member(obj, name)
        except RuntimeErrorTT:
            if isinstance(obj, dict) and not isinstance(obj, Module):
                raise RuntimeErrorTT(f"Maps have no method '{name}'", "type", hint=nearest(name, self.methods["map"])) from None
            raise
        return self.begin_call(fn, args, kwargs)

    # --- patterns ----------------------------------------------------------
    def match(self, pattern, value, out):
        """Test a value against a pattern, appending what it binds to `out`."""
        kind = type(pattern)
        if kind is N.PName:
            if pattern.type_name is not None and not has_type(value, pattern.type_name):
                return False
            if pattern.name is not None:
                out.append(value)
            return True
        if kind is N.PLiteral:
            return equal(value, pattern.value)
        if kind is N.PRange:
            return is_number(value) and pattern.low <= value <= pattern.high
        if kind is N.POr:
            return any(self.match(option, value, []) for option in pattern.options)
        if kind is N.PList:
            count = len(pattern.items)
            if not isinstance(value, list) or (len(value) != count if pattern.rest is None else len(value) < count):
                return False
            if not all(self.match(p, v, out) for p, v in zip(pattern.items, value)):
                return False
            if pattern.rest:
                out.append(value[count:])
            return True
        if pattern.type_name is not None and not has_type(value, pattern.type_name):
            return False
        fields = value.fields if isinstance(value, Instance) else value
        if not isinstance(fields, dict) or isinstance(fields, Module):
            return False
        return all(key in fields and self.match(p, fields[key], out) for key, p in pattern.pairs)


# --- less common instructions ----------------------------------------------------
# Each handler may return a Frame, which the main loop then runs.
HANDLERS = [None] * len(C.OPS)


def _op(fn):
    HANDLERS[getattr(C, fn.__name__.rstrip("_").upper())] = fn
    return fn


@_op
def store_cell(vm, frame, stack, arg):
    frame.locals[arg].value = stack[-1]


@_op
def decl_cell(vm, frame, stack, arg):
    frame.locals[arg] = Cell(stack.pop())          # a fresh variable each time round a loop


@_op
def store_free(vm, frame, stack, arg):
    frame.cells[arg].value = stack[-1]


@_op
def dup(vm, frame, stack, arg):
    stack.append(stack[-1])


@_op
def dup2(vm, frame, stack, arg):
    stack.extend(stack[-2:])


@_op
def statement(vm, frame, stack, arg):
    if vm.hook is not None:
        line, column = frame.code.positions[frame.ip - 1]
        vm.hook(vm, frame, arg, line, column)


@_op
def binary(vm, frame, stack, arg):
    b = stack.pop()
    stack[-1] = vm.binary(arg, stack[-1], b)


@_op
def negate(vm, frame, stack, arg):
    if not is_number(stack[-1]):
        raise RuntimeErrorTT(f"Unary - expects a number, got {describe(stack[-1])}", "type")
    stack[-1] = -stack[-1]


@_op
def invert(vm, frame, stack, arg):
    if type(stack[-1]) is not int:
        raise RuntimeErrorTT(f"~ expects a whole number, got {describe(stack[-1])}", "type")
    stack[-1] = ~stack[-1]


@_op
def not_(vm, frame, stack, arg):
    stack[-1] = not truthy(stack[-1])



@_op
def truth(vm, frame, stack, arg):
    stack[-1] = truthy(stack[-1])


@_op
def type_test(vm, frame, stack, arg):
    name, negate_ = arg
    stack[-1] = has_type(stack[-1], name) is not negate_


@_op
def jump_if_true(vm, frame, stack, arg):
    if truthy(stack.pop()):
        frame.ip = arg


@_op
def jump_if_not_null(vm, frame, stack, arg):
    if stack[-1] is not None:
        frame.ip = arg
    else:
        stack.pop()


@_op
def jump_if_null(vm, frame, stack, arg):
    if stack[-1] is None:
        frame.ip = arg


@_op
def default(vm, frame, stack, arg):
    value = frame.locals[arg[0]]
    if (value.value if type(value) is Cell else value) is not UNSET:
        frame.ip = arg[1]


@_op
def store_global(vm, frame, stack, arg):
    space = frame.globals
    if arg in space.constants:
        raise RuntimeErrorTT(f"'{arg}' is a constant and cannot be changed", "name")
    if arg not in space.values:
        if arg in space.builtins:
            raise RuntimeErrorTT(f"'{arg}' is built in", "name", hint=f"Use 'let {arg} = ...' to make your own.")
        raise RuntimeErrorTT(f"Cannot assign unknown name '{arg}'", "name",
                             hint=suggest(arg, space.values) or f"Create it first: let {arg} = ...")
    space.values[arg] = stack[-1]


@_op
def def_global(vm, frame, stack, arg):
    if arg in frame.globals.constants:
        raise RuntimeErrorTT(f"'{arg}' is a constant and cannot be redefined", "name")
    frame.globals.values[arg] = stack.pop()


@_op
def def_const(vm, frame, stack, arg):
    def_global(vm, frame, stack, arg)
    frame.globals.constants.add(arg)


@_op
def member(vm, frame, stack, arg):
    stack[-1] = vm.member(stack[-1], arg)


@_op
def safe_member(vm, frame, stack, arg):
    obj = stack[-1]
    if obj is None or (isinstance(obj, dict) and not isinstance(obj, Module) and arg not in obj):
        stack[-1] = None
    else:
        stack[-1] = vm.member(obj, arg)


@_op
def slice_(vm, frame, stack, arg):
    stop, start = stack.pop(), stack.pop()
    obj = stack[-1]
    if not isinstance(obj, (str, list)):
        raise RuntimeErrorTT(f"Cannot slice {describe(obj)}", "type")
    part = obj[None if start is None else vm.position(start):None if stop is None else vm.position(stop)]
    stack[-1] = traced(part, obj.origin) if type(obj) is TracedStr else part



@_op
def store_index(vm, frame, stack, value_last):
    # value_last: [obj, key, value] from a compound assignment; otherwise [value, obj, key]
    if value_last:
        value, key, obj = stack.pop(), stack.pop(), stack.pop()
    else:
        key, obj, value = stack.pop(), stack.pop(), stack.pop()
    if isinstance(obj, Module):
        raise RuntimeErrorTT(f"Module {obj.name} is read-only", "type")
    if isinstance(obj, dict):
        if isinstance(key, bool) or not isinstance(key, (str, int, float)):
            raise RuntimeErrorTT(f"Map keys must be strings or numbers, not {describe(key)}", "key")
        obj[key] = value
    elif isinstance(obj, list):
        try:
            obj[vm.position(key)] = value
        except IndexError:
            raise RuntimeErrorTT(f"Index {key} is outside this list of {len(obj)}", "index", hint="Use push() to add an item.") from None
    else:
        raise RuntimeErrorTT(f"Items of {describe(obj)} cannot be assigned", "type",
                             hint="Strings never change; build a new one." if isinstance(obj, str) else None)
    stack.append(value)


@_op
def store_member(vm, frame, stack, arg):
    name, value_last = arg
    if value_last:
        value, obj = stack.pop(), stack.pop()
    else:
        obj, value = stack.pop(), stack.pop()
    if isinstance(obj, Instance):
        if name not in obj.fields:
            raise RuntimeErrorTT(f"{obj.type.name} has no field '{name}'", "key", hint=nearest(name, obj.fields))
        obj.fields[name] = value
    elif isinstance(obj, dict) and not isinstance(obj, Module):
        obj[name] = value
    elif isinstance(obj, Module):
        raise RuntimeErrorTT(f"Module {obj.name} is read-only", "type")
    else:
        raise RuntimeErrorTT(f"Properties of {describe(obj)} cannot be assigned", "type")
    stack.append(value)


def _keywords(stack, names):
    if not names:
        return {}
    values = stack[-len(names):]
    del stack[-len(names):]
    return dict(zip(names, values))


def _start(stack, result):
    if type(result) is Frame:
        return result
    stack.append(result)
    return None


@_op
def call_ex(vm, frame, stack, arg):
    kwargs, args, fn = _keywords(stack, arg), stack.pop(), stack.pop()
    return _start(stack, vm.begin_call(fn, args, kwargs))


@_op
def call_method(vm, frame, stack, arg):
    name, count = arg
    args = stack[-count:] if count else []
    del stack[len(stack) - count:]
    return _start(stack, vm.begin_method(stack.pop(), name, args, None))


@_op
def call_method_ex(vm, frame, stack, arg):
    kwargs, args, obj = _keywords(stack, arg[1]), stack.pop(), stack.pop()
    return _start(stack, vm.begin_method(obj, arg[0], args, kwargs))


@_op
def build_list(vm, frame, stack, arg):
    items = stack[len(stack) - arg:]
    del stack[len(stack) - arg:]
    stack.append(items)


@_op
def build_list_ex(vm, frame, stack, flags):
    parts = stack[len(stack) - len(flags):]
    del stack[len(stack) - len(flags):]
    out = []
    for part, spread in zip(parts, flags):
        if spread:
            out.extend(vm.items(part))
        else:
            out.append(part)
    stack.append(out)


def _map_key(key):
    if isinstance(key, bool) or not isinstance(key, (str, int, float)):
        raise RuntimeErrorTT(f"Map keys must be strings or numbers, not {describe(key)}", "key")
    return key


@_op
def build_map(vm, frame, stack, count):
    parts = stack[len(stack) - 2 * count:]
    del stack[len(stack) - 2 * count:]
    stack.append({_map_key(parts[i]): parts[i + 1] for i in range(0, 2 * count, 2)})


@_op
def build_map_ex(vm, frame, stack, flags):
    size = sum(1 if spread else 2 for spread in flags)
    parts = iter(stack[len(stack) - size:])
    del stack[len(stack) - size:]
    out = {}
    for spread in flags:
        if spread:
            value = next(parts)
            value = value.fields if isinstance(value, Instance) else value
            if not isinstance(value, dict) or isinstance(value, Module):
                raise RuntimeErrorTT(f"Only a map can be spread into a map, not {describe(value)}", "type")
            out.update(value)
        else:
            key = _map_key(next(parts))
            out[key] = next(parts)
    stack.append(out)


@_op
def build_string(vm, frame, stack, specs):
    count = len(specs)
    parts = stack[len(stack) - count:]
    del stack[len(stack) - count:]
    out, sources = [], frozenset()
    for part, spec in zip(parts, specs):
        if spec:
            if not isinstance(part, (int, float, str)) or isinstance(part, bool):
                part = stringify(part)
            try:
                out.append(format(part, spec))
            except ValueError:
                raise RuntimeErrorTT(f"Format '{spec}' does not suit {describe(part)}", "value") from None
        else:
            out.append(part if type(part) is str else stringify(part))
        if not isinstance(part, (int, float)) and type(part) is not str:
            sources |= origins(part)
    text = "".join(out)
    if len(text) > MAX_ITEMS:
        raise RuntimeErrorTT("That string would be too long", "limit")
    stack.append(traced(text, sources) if sources else text)


@_op
def append(vm, frame, stack, slot):
    frame.locals[slot].append(stack.pop())


@_op
def map_add(vm, frame, stack, slot):
    value, key = stack.pop(), _map_key(stack.pop())
    frame.locals[slot][key] = value


@_op
def iter_(vm, frame, stack, arg):
    slot, names = arg
    value = stack.pop()
    if names == 2 and isinstance(value, dict) and not isinstance(value, Module):
        frame.locals[slot] = iter([[k, v] for k, v in value.items()])
    else:
        frame.locals[slot] = vm.iterate(value)



@_op
def unpack(vm, frame, stack, arg):
    slot, pattern, _ = arg
    value, out = frame.locals[slot], []
    if not vm.match(pattern, value, out):
        if isinstance(pattern, N.PList) and isinstance(value, list):
            wanted = f"{len(pattern.items)}{' or more' if pattern.rest is not None else ''}"
            raise RuntimeErrorTT(f"Expected {wanted} items to unpack, got {len(value)}", "value")
        if isinstance(pattern, N.PMap) and isinstance(value, (dict, Instance)):
            fields = value.fields if isinstance(value, Instance) else value
            missing = [str(k) for k, _ in pattern.pairs if k not in fields]
            raise RuntimeErrorTT(f"Cannot unpack: no key {', '.join(missing) or 'matching this shape'}", "key")
        raise RuntimeErrorTT(f"Cannot unpack {describe(value)} this way", "type")
    stack.extend(out)


@_op
def match(vm, frame, stack, arg):
    slot, pattern, fail = arg
    out = []
    if vm.match(pattern, frame.locals[slot], out):
        stack.extend(out)
    else:
        frame.ip = fail


@_op
def no_match(vm, frame, stack, slot):
    shown = stringify(frame.locals[slot], True)
    raise RuntimeErrorTT(f"No match arm accepts {shown[:80]}{'…' if len(shown) > 80 else ''}", "match",
                         hint="Add a final '_ => ...' arm to catch everything else.")


@_op
def function(vm, frame, stack, arg):
    code, sources = arg
    cells = tuple(frame.locals[i] if kind == "local" else frame.cells[i] for kind, i in sources)
    stack.append(Function(code.name, code, cells, frame.globals))


@_op
def record(vm, frame, stack, arg):
    name, fields, method_names = arg
    methods = stack[len(stack) - len(method_names):]
    del stack[len(stack) - len(method_names):]
    constructor = stack.pop()
    made = RecordType(name, fields, constructor, {m: f for m, f in zip(method_names, methods)})
    constructor.record = made
    stack.append(made)


@_op
def new_record(vm, frame, stack, arg):
    made = frame.fn.record
    stack[-1] = Instance(made, dict(zip(made.fields, stack[-1])))


@_op
def throw(vm, frame, stack, arg):
    value = stack.pop()
    if isinstance(value, dict) and "message" in value:
        raise RuntimeErrorTT(stringify(value["message"]), str(value.get("kind", "user")), dict(value))
    if isinstance(value, Instance) and "message" in value.fields:
        raise RuntimeErrorTT(stringify(value.fields["message"]), value.type.name, value)
    raise RuntimeErrorTT(stringify(value), "user", value)


@_op
def try_(vm, frame, stack, arg):
    frame.handlers.append((arg, len(stack), frame.scope))



@_op
def end_try(vm, frame, stack, arg):
    frame.handlers.pop()


@_op
def rethrow(vm, frame, stack, arg):
    value = stack.pop()
    error = RuntimeErrorTT(value["message"], value["kind"], value)
    error.line, error.column = value["line"], value["column"]
    raise error


@_op
def enter_scope(vm, frame, stack, arg):
    frame.scope = vm.policy.enter(vm, stack.pop(), frame.scope)


@_op
def leave_scope(vm, frame, stack, arg):
    frame.scope = frame.scope.parent


@_op
def declare(vm, frame, stack, arg):
    kind, name, keys = arg
    values = stack[len(stack) - len(keys):]
    del stack[len(stack) - len(keys):]
    vm.declare(kind, name, dict(zip(keys, values)), frame.globals)


@_op
def import_(vm, frame, stack, arg):
    path, names = arg
    module = vm.import_file(path, frame.code.filename)
    if names is None:
        stack.append(module)
        return
    for name in names:
        stack.append(vm.member(module, name))



@_op
def register_test(vm, frame, stack, arg):
    vm.tests.append((arg, stack.pop()))


VM.handlers = HANDLERS
