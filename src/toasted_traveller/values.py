"""Toast values and the rules that make them Toast's rather than Python's.

Numbers, strings, booleans, null, lists and maps are represented by the matching
Python objects. Everything observable about them (equality, ordering, truthiness,
text form, type names) goes through this module.
"""
import json
import re
import sys

from .errors import RuntimeErrorTT

MAX_ITEMS = 50_000_000        # longest string or list one operation may build
MAX_BITS = 4_000_000          # largest integer one operation may build

# factorial(5000) is allowed but has 16,326 digits: more than Python's default
# int-to-text limit. Keep a limit, just a high enough one.
if hasattr(sys, "set_int_max_str_digits") and 0 < sys.get_int_max_str_digits() < 20_000:
    sys.set_int_max_str_digits(20_000)


class _Unset:
    __slots__ = ()

    def __repr__(self):
        return "<unset>"


UNSET = _Unset()


class Cell:
    """A variable captured by a closure."""
    __slots__ = ("value",)

    def __init__(self, value):
        self.value = value


# --- values that remember which evidence produced them ------------------------
class TracedStr(str):
    origin = frozenset()


class TracedMap(dict):
    origin = frozenset()


class TracedList(list):
    origin = frozenset()


def traced(value, origin):
    """Copy strings, lists and maps (deeply) so that they remember `origin`."""
    if isinstance(value, str):
        out = TracedStr(value)
    elif isinstance(value, Module):
        return value
    elif isinstance(value, dict):
        out = TracedMap((k, traced(v, origin)) for k, v in value.items())
    elif isinstance(value, (list, tuple)):
        out = TracedList(traced(v, origin) for v in value)
    else:
        return value
    out.origin = origin | getattr(value, "origin", frozenset())
    return out


def origins(value, _seen=None):
    """Every evidence id that contributed to a value."""
    found = set(getattr(value, "origin", ()))
    if isinstance(value, Instance):
        value = value.fields
    if isinstance(value, (dict, list, tuple)) and not isinstance(value, Module):
        seen = _seen if _seen is not None else set()
        if id(value) in seen:
            return found
        seen.add(id(value))
        for child in (value.values() if isinstance(value, dict) else value):
            if not isinstance(child, (int, float, type(None))):
                found |= origins(child, seen)
    return found


# --- object types -------------------------------------------------------------
class Sealed:
    """A secret. It never appears in output, errors, evidence or reports."""
    __slots__ = ("_value",)

    def __init__(self, value):
        self._value = value

    def reveal(self):
        return self._value

    def __repr__(self):
        return "<sealed>"

    __str__ = __repr__


class Function:
    __slots__ = ("name", "code", "cells", "globals", "record")

    def __init__(self, name, code, cells, globals_, record=None):
        self.name, self.code, self.cells, self.globals, self.record = name, code, cells, globals_, record

    def __repr__(self):
        return f"<fn {self.name}>"


class BoundMethod:
    __slots__ = ("receiver", "fn", "name")

    def __init__(self, receiver, fn, name):
        self.receiver, self.fn, self.name = receiver, fn, name

    def __repr__(self):
        return f"<method {self.name}>"


class RecordType:
    __slots__ = ("name", "fields", "constructor", "methods")

    def __init__(self, name, fields, constructor, methods):
        self.name, self.fields, self.constructor, self.methods = name, fields, constructor, methods

    def __repr__(self):
        return f"<record {self.name}>"


class Instance:
    __slots__ = ("type", "fields")

    def __init__(self, type_, fields):
        self.type, self.fields = type_, fields

    def __repr__(self):
        return stringify(self)


class Module(dict):
    """A read-only namespace: a standard-library module or an imported file."""

    def __init__(self, name, items):
        super().__init__(items)
        self.name = name

    def __repr__(self):
        return f"<module {self.name}>"

    __hash__ = object.__hash__


class Generator:
    __slots__ = ("vm", "frame", "name", "running", "done")

    def __init__(self, vm, frame, name):
        self.vm, self.frame, self.name = vm, frame, name
        self.running = self.done = False

    def __iter__(self):
        return self

    def __next__(self):
        return self.vm.resume(self)

    def __repr__(self):
        return f"<generator {self.name}>"


# --- rules -------------------------------------------------------------------
TYPE_NAMES = ("number", "string", "boolean", "null", "list", "map", "function", "module",
              "generator", "sealed", "record")


def is_number(value):
    return type(value) is int or type(value) is float or (isinstance(value, (int, float)) and not isinstance(value, bool))


def type_name(value):
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "list"
    if isinstance(value, Module):
        return "module"
    if isinstance(value, dict):
        return "map"
    if isinstance(value, Instance):
        return value.type.name
    if isinstance(value, Generator):
        return "generator"
    if isinstance(value, Sealed):
        return "sealed"
    if isinstance(value, RecordType):
        return "record"
    return "function"


def has_type(value, name):
    """`value is name`. Maps with a `kind`, such as findings, also match by kind."""
    if type_name(value) == name:
        return True
    if isinstance(value, dict) and not isinstance(value, Module):
        return value.get("kind") == name
    return name == "record" and isinstance(value, Instance)


def truthy(value):
    if value is None or value is False:
        return False
    if value is True:
        return True
    return not (isinstance(value, (int, float, str)) and (value == 0 or value == ""))


def equal(a, b, _depth=0):
    if a is b:
        return True
    kind_a, kind_b = type(a), type(b)
    if kind_a is kind_b and (kind_a is int or kind_a is str or kind_a is float):
        return a == b
    if isinstance(a, bool) or isinstance(b, bool):
        return False                            # True is True was handled above
    if isinstance(a, (int, float)):
        return isinstance(b, (int, float)) and a == b
    if isinstance(a, str):
        return isinstance(b, str) and a == b
    if _depth > 200:
        raise RuntimeErrorTT("These values are nested too deeply to compare", "limit")
    if isinstance(a, Sealed) and isinstance(b, Sealed):
        return equal(a.reveal(), b.reveal(), _depth + 1)
    if isinstance(a, Module) or isinstance(b, Module):
        return False
    if isinstance(a, list):
        return isinstance(b, list) and len(a) == len(b) and all(equal(x, y, _depth + 1) for x, y in zip(a, b))
    if isinstance(a, dict):
        return (isinstance(b, dict) and a.keys() == b.keys()
                and all(equal(v, b[k], _depth + 1) for k, v in a.items()))
    if isinstance(a, Instance):
        return isinstance(b, Instance) and a.type is b.type and equal(a.fields, b.fields, _depth + 1)
    return False


def compare(a, b):
    """-1, 0 or 1 for two numbers, two strings or two lists; anything else is an error."""
    if (is_number(a) and is_number(b)) or (isinstance(a, str) and isinstance(b, str)):
        return (a > b) - (a < b)
    if isinstance(a, list) and isinstance(b, list):
        for x, y in zip(a, b):
            order = compare(x, y)
            if order:
                return order
        return (len(a) > len(b)) - (len(a) < len(b))
    raise RuntimeErrorTT(f"Cannot order {describe(a)} and {describe(b)}", "type",
                         hint="Only two numbers, two strings or two lists have an order.")


def contains(container, item):
    if isinstance(container, str):
        if not isinstance(item, str):
            raise RuntimeErrorTT(f"'in' a string needs a string, got {describe(item)}", "type")
        return item in container
    if isinstance(container, Instance):
        return item in container.fields
    if isinstance(container, dict):
        return not isinstance(item, bool) and isinstance(item, (str, int, float)) and item in container
    if isinstance(container, list):
        return any(equal(x, item) for x in container)
    raise RuntimeErrorTT(f"'in' needs a string, list or map, got {describe(container)}", "type")


def describe(value):
    """A type name with its article, for error messages."""
    name = type_name(value)
    if name == "null":
        return name
    return ("an " if name[0].lower() in "aeiou" else "a ") + name


IDENTIFIER = re.compile(r"[A-Za-z_]\w*\Z")


def stringify(value, nested=False, _stack=()):
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False) if nested else str(value)
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, (int, float)):
        try:
            return str(value)
        except ValueError:
            raise RuntimeErrorTT("That number has too many digits to print", "limit") from None
    if isinstance(value, Module):
        return repr(value)
    if isinstance(value, (list, tuple, dict, Instance)):
        if id(value) in _stack:
            return "..."
        if len(_stack) > 150:
            raise RuntimeErrorTT("That value is nested too deeply to print", "limit")
        stack = (*_stack, id(value))
        if isinstance(value, (list, tuple)):
            return "[" + ", ".join(stringify(x, True, stack) for x in value) + "]"
        items = value.fields if isinstance(value, Instance) else value
        body = ", ".join(f"{_key(k)}: {stringify(v, True, stack)}" for k, v in items.items())
        return f"{value.type.name}({body})" if isinstance(value, Instance) else "{" + body + "}"
    if isinstance(value, (Sealed, Function, BoundMethod, RecordType, Generator)) or hasattr(value, "fn"):
        return repr(value)
    return str(value)


def _key(key):
    return key if isinstance(key, str) and IDENTIFIER.match(key) else stringify(key, True)


def pretty(value, width=88, indent=0):
    """Multi-line text for values too wide for one line."""
    flat = stringify(value, True)
    if len(flat) + indent <= width or isinstance(value, Module):
        return flat
    pad = " " * (indent + 2)
    if isinstance(value, (list, tuple)) and value:
        body = ",\n".join(pad + pretty(x, width, indent + 2) for x in value)
        return "[\n" + body + "\n" + " " * indent + "]"
    if isinstance(value, (dict, Instance)):
        items = value.fields if isinstance(value, Instance) else value
        if items:
            body = ",\n".join(f"{pad}{_key(k)}: {pretty(v, width, indent + 2)}" for k, v in items.items())
            head = value.type.name + "(" if isinstance(value, Instance) else "{"
            return head + "\n" + body + "\n" + " " * indent + (")" if isinstance(value, Instance) else "}")
    return flat


def plain(value, _depth=0):
    """Convert to JSON-safe data. Secrets are redacted."""
    if _depth > 100:
        raise RuntimeErrorTT("That value is nested too deeply", "limit")
    if value is None or isinstance(value, (bool, int, float)):
        return value
    if isinstance(value, str):
        return str(value)
    if isinstance(value, Instance):
        return {"kind": value.type.name, **plain(value.fields, _depth + 1)}
    if isinstance(value, dict) and not isinstance(value, Module):
        return {k if isinstance(k, str) else str(k): plain(v, _depth + 1) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [plain(v, _depth + 1) for v in value]
    if isinstance(value, Sealed):
        return "<sealed>"
    raise RuntimeErrorTT(f"{describe(value).capitalize()} cannot be turned into data", "type")
