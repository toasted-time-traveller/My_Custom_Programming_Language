"""Built-in functions and the methods of strings, lists, maps and numbers.

Collection functions take the collection first, so three spellings all work:
    filter(xs, f)      xs |> filter(f)      xs.filter(f)
"""
import functools
import math
import random

from .errors import ExitProgram, RuntimeErrorTT
from .native import Native
from .values import (Generator, Instance, Module, Sealed, compare, contains, describe, equal, is_number, plain, pretty,
                     stringify, truthy, type_name)


def need(value, kind, what):
    ok = {"list": isinstance(value, list), "string": isinstance(value, str), "number": is_number(value),
          "map": isinstance(value, dict) and not isinstance(value, Module), "int": type(value) is int}[kind]
    if not ok:
        article = {"int": "a whole number"}.get(kind, f"a {kind}")
        raise RuntimeErrorTT(f"{what} needs {article}, got {describe(value)}", "type")
    return value


# --- conversion ------------------------------------------------------------------
def to_int(value, base=10):
    """Convert to a whole number, dropping any fraction. Text may be in another base."""
    if isinstance(value, bool):
        return int(value)
    try:
        return int(value, base) if isinstance(value, str) else int(value)
    except (ValueError, TypeError, OverflowError):
        raise RuntimeErrorTT(f"Cannot convert {stringify(value, True)} to number", "value") from None


def to_float(value):
    """Convert to a number with a fraction."""
    try:
        return float(value)
    except (ValueError, TypeError, OverflowError):
        raise RuntimeErrorTT(f"Cannot convert {stringify(value, True)} to number", "value") from None


def length(value):
    """How many characters, items or keys."""
    if isinstance(value, Instance):
        return len(value.fields)
    if not isinstance(value, (str, list, dict)):
        raise RuntimeErrorTT(f"len() expects a string, list or map, got {describe(value)}", "type")
    return len(value)


def make_range(*args):
    """range(stop), range(start, stop) or range(start, stop, step); stop is not included."""
    if not 1 <= len(args) <= 3:
        raise RuntimeErrorTT("range() expects 1 to 3 arguments", "type")
    made = range(*(to_int(a) for a in args))
    if len(made) > 5_000_000:
        raise RuntimeErrorTT("range() is limited to 5,000,000 items", "limit")
    return list(made)


def random_int(low, high):
    """A random whole number from low to high, inclusive. Not for secrets."""
    low, high = int(low), int(high)
    if high - low > 10 ** 9:
        raise RuntimeErrorTT("Random range is too large", "limit")
    return random.randint(low, high)


def shuffle(items):
    """A shuffled copy of a list."""
    return random.sample(need(items, "list", "shuffle"), len(items))


def choice(items):
    """One random item."""
    if not len(items):
        raise RuntimeErrorTT("Cannot choose from an empty list", "value")
    return random.choice(items)


# --- numbers -----------------------------------------------------------------
def _extreme(name, sign):
    def pick(vm, *values, by=None):
        items = vm.items(values[0]) if len(values) == 1 else list(values)
        if not items:
            raise RuntimeErrorTT(f"{name} needs at least one value", "value")
        key = (lambda v: vm.call(by, v)) if by is not None else (lambda v: v)
        best, best_key = items[0], key(items[0])
        for item in items[1:]:
            item_key = key(item)
            if compare(item_key, best_key) * sign > 0:
                best, best_key = item, item_key
        return best
    pick.__doc__ = f"The {'largest' if sign > 0 else 'smallest'} of some values, or of a list."
    return pick


def total(vm, items):
    """Add up a list of numbers."""
    out = 0
    for item in vm.items(items):
        out += need(item, "number", "sum")
    return out


def rounded(value, digits=0):
    """Round to a number of decimal places."""
    need(value, "number", "round")
    return round(value, digits) if digits else round(value)


def absolute(value):
    """The size of a number, ignoring its sign."""
    return abs(need(value, "number", "abs"))


def clamp(value, low, high):
    """Keep a number between two limits."""
    return min(max(need(value, "number", "clamp"), low), high)


# --- lists and other sequences ---------------------------------------------------
def push(items, *values):
    """Add values to the end of a list, and return the list."""
    need(items, "list", "push").extend(values)
    return items


def pop(items, at=-1):
    """Remove and return an item, the last one by default."""
    need(items, "list", "pop")
    if not items:
        raise RuntimeErrorTT("Cannot pop from an empty list", "index", hint="The bread bin is empty.")
    try:
        return items.pop(need(at, "int", "pop"))
    except IndexError:
        raise RuntimeErrorTT(f"Index {at} is outside this list of {len(items)}", "index") from None


def insert(items, at, value):
    """Put a value into a list before position `at`."""
    need(items, "list", "insert").insert(need(at, "int", "insert"), value)
    return items


def first(items, otherwise=None):
    """The first item, or a fallback if there are none."""
    return items[0] if len(items) else otherwise


def last(items, otherwise=None):
    """The last item, or a fallback if there are none."""
    return items[-1] if len(items) else otherwise


def mapped(vm, items, fn):
    """Apply a function to every item."""
    return [vm.call(fn, item) for item in vm.items(items)]


def filtered(vm, items, fn):
    """Keep the items for which the function says yes. On a map, fn takes (key, value)."""
    if isinstance(items, dict):
        return {k: v for k, v in list(items.items()) if truthy(vm.call(fn, k, v))}
    return [item for item in vm.items(items) if truthy(vm.call(fn, item))]


_NOTHING = object()


def reduced(vm, items, fn, start=_NOTHING):
    """Combine items one at a time: fn(so_far, item)."""
    items = vm.items(items)
    if start is _NOTHING:
        if not items:
            raise RuntimeErrorTT("reduce needs a starting value for an empty list", "value")
        start, items = items[0], items[1:]
    for item in items:
        start = vm.call(fn, start, item)
    return start


def each(vm, items, fn):
    """Call a function for every item, and return the items."""
    for item in vm.items(items):
        vm.call(fn, item)
    return items


def any_of(vm, items, fn=None):
    """Is any item truthy, or accepted by the function?"""
    return any(truthy(item if fn is None else vm.call(fn, item)) for item in vm.items(items))


def all_of(vm, items, fn=None):
    """Is every item truthy, or accepted by the function?"""
    return all(truthy(item if fn is None else vm.call(fn, item)) for item in vm.items(items))


def find(vm, items, fn, otherwise=None):
    """The first item the function accepts."""
    return next((item for item in vm.items(items) if truthy(vm.call(fn, item))), otherwise)


def ordered(vm, items, by=None, desc=False):
    """A sorted copy. `by` picks what to sort on: a function or a key name."""
    items = vm.items(items)
    if by is None:
        keys = items
    elif isinstance(by, str):
        keys = [vm.member(item, by) for item in items]
    else:
        keys = [vm.call(by, item) for item in items]
    if all(type(k) is int or type(k) is float for k in keys) or all(type(k) is str for k in keys):
        order = sorted(range(len(items)), key=keys.__getitem__, reverse=truthy(desc))
    else:
        order = sorted(range(len(items)), key=functools.cmp_to_key(lambda a, b: compare(keys[a], keys[b])), reverse=truthy(desc))
    return [items[i] for i in order]


def _hashable(value):
    return (type(value) is bool, value) if value is None or isinstance(value, (str, int, float)) else None


def unique(vm, items):
    """Drop repeated items, keeping the first of each."""
    seen, out = set(), []
    for item in vm.items(items):
        key = _hashable(item)
        if key is None:
            if not any(equal(item, other) for other in out):
                out.append(item)
        elif key not in seen:
            seen.add(key)
            out.append(item)
    return out


def _group_key(vm, item, by):
    key = vm.member(item, by) if isinstance(by, str) else vm.call(by, item)
    return key if isinstance(key, (str, int, float)) and not isinstance(key, bool) else stringify(key)


def group_by(vm, items, by):
    """A map from each key to the items that share it."""
    out = {}
    for item in vm.items(items):
        out.setdefault(_group_key(vm, item, by), []).append(item)
    return out


def count_by(vm, items, by=None):
    """A map from each key (or each item) to how often it appears."""
    out = {}
    for item in vm.items(items):
        key = _group_key(vm, item, by if by is not None else identity)
        out[key] = out.get(key, 0) + 1
    return out


identity = Native("identity", lambda value: value)


def flatten(vm, items):
    """Join a list of lists into one list."""
    out = []
    for item in vm.items(items):
        out.extend(item) if isinstance(item, list) else out.append(item)
    return out


def zipped(vm, *lists):
    """Pair up items by position, stopping at the shortest list."""
    return [list(group) for group in zip(*(vm.items(x) for x in lists))]


def enumerated(vm, items, start=0):
    """Pairs of [position, item]."""
    return [[i, item] for i, item in enumerate(vm.items(items), start)]


def chunk(vm, items, size):
    """Split into lists of at most `size` items."""
    if need(size, "int", "chunk") < 1:
        raise RuntimeErrorTT("chunk needs a size of at least 1", "value")
    items = vm.items(items)
    return [items[i:i + size] for i in range(0, len(items), size)]


def take(vm, items, count):
    """The first `count` items. Works on endless generators."""
    out = []
    source = vm.iterate(items)
    while len(out) < need(count, "int", "take"):
        try:
            out.append(next(source))
        except StopIteration:
            break
    return "".join(out) if isinstance(items, str) else out


def drop(vm, items, count):
    """Everything after the first `count` items."""
    items = items if isinstance(items, str) else vm.items(items)
    return items[max(0, need(count, "int", "drop")):]


def partition(vm, items, fn):
    """Two lists: the items the function accepts, and the rest."""
    yes, no = [], []
    for item in vm.items(items):
        (yes if truthy(vm.call(fn, item)) else no).append(item)
    return [yes, no]


def reverse(items):
    """A reversed copy of a list or string."""
    if not isinstance(items, (str, list)):
        raise RuntimeErrorTT(f"reverse needs a string or list, got {describe(items)}", "type")
    return items[::-1]


def index_of(items, value):
    """The position of a value, or -1."""
    if isinstance(items, str):
        return items.find(need(value, "string", "index_of"))
    return next((i for i, item in enumerate(need(items, "list", "index_of")) if equal(item, value)), -1)


def join(vm, items, separator=""):
    """Join items into text."""
    return str(separator).join(stringify(item) for item in vm.items(items))


def copy(value):
    """A shallow copy."""
    if isinstance(value, Instance):
        return Instance(value.type, dict(value.fields))
    return list(value) if isinstance(value, list) else dict(value) if isinstance(value, dict) else value


# --- maps ----------------------------------------------------------------------
def _fields(value, what):
    return value.fields if isinstance(value, Instance) else value if isinstance(value, Module) else need(value, "map", what)


def keys(value):
    """The keys of a map, in order."""
    return list(_fields(value, "keys"))


def values(value):
    """The values of a map, in order."""
    return list(_fields(value, "values").values())


def items(value):
    """Pairs of [key, value]."""
    return [[k, v] for k, v in _fields(value, "items").items()]


def get(container, key, otherwise=None):
    """Look something up, with a fallback instead of an error."""
    if isinstance(container, list):
        return container[key] if type(key) is int and -len(container) <= key < len(container) else otherwise
    return _fields(container, "get").get(key, otherwise)


def has(container, key):
    """Does the map have this key, or the list this item?"""
    return contains(container, key)


def remove(container, key):
    """Remove a key from a map, or the first matching item from a list. Returns the container."""
    if isinstance(container, list):
        at = index_of(container, key)
        if at >= 0:
            del container[at]
    else:
        need(container, "map", "remove").pop(key, None)
    return container


def merge(*maps):
    """Combine maps into a new one; later ones win."""
    out = {}
    for value in maps:
        out.update(need(value, "map", "merge"))
    return out


# --- strings ---------------------------------------------------------------------
def split(text, separator=None):
    """Split text on a separator, or on white space."""
    return str(text).split(separator)


def replace(text, old, new):
    """Replace every occurrence of some text."""
    return text.replace(old, new)


def _pad(name, fill_left):
    def pad(text, width, fill=" "):
        if need(width, "int", name) > 100_000 or len(need(fill, "string", name)) != 1:
            raise RuntimeErrorTT(f"{name} needs a sensible width and a single fill character", "value")
        text = stringify(text)
        return text.rjust(width, fill) if fill_left else text.ljust(width, fill)
    pad.__doc__ = f"Pad text on the {'left' if fill_left else 'right'} to a width."
    return pad


def char_codes(text):
    """The UTF-8 bytes of some text, as numbers."""
    return list(need(text, "string", "bytes").encode())


def from_codes(codes):
    """Turn a list of byte values back into text."""
    return bytes(codes).decode("utf-8", "replace")


def seal(value):
    """Wrap a secret so that it can be used but never printed, logged or reported."""
    return value if isinstance(value, Sealed) else Sealed(value)


def reveal(value):
    """Take a secret out of its seal."""
    return value.reveal() if isinstance(value, Sealed) else value


# --- assertions --------------------------------------------------------------------
def check(value, message="Assertion failed"):
    """Stop unless the value is truthy."""
    if not truthy(value):
        raise RuntimeErrorTT(stringify(message), "assert")
    return True


def check_equal(actual, wanted, message="Values are not equal"):
    """Stop unless two values are equal."""
    if not equal(actual, wanted):
        raise RuntimeErrorTT(f"{message}: {stringify(actual, True)} != {stringify(wanted, True)}", "assert")
    return True


def check_throws(vm, fn, containing=""):
    """Stop unless calling fn fails, optionally with some text in the message."""
    try:
        vm.call(fn)
    except RuntimeErrorTT as error:
        if error.fatal:
            raise
        if containing not in error.message:
            raise RuntimeErrorTT(f"Expected an error containing {containing!r}, got: {error.message}", "assert") from None
        return error.message
    raise RuntimeErrorTT("Expected an error, but nothing went wrong", "assert")


def leave(code=0):
    """End the program."""
    raise ExitProgram(need(code, "int", "exit"))


FUNCTIONS = {
    "str": stringify, "int": to_int, "float": to_float, "bool": truthy, "type": type_name, "len": length,
    "range": make_range, "abs": absolute, "sum": total, "round": rounded, "min": _extreme("min", -1),
    "max": _extreme("max", 1), "clamp": clamp, "floor": lambda n: math.floor(n), "ceil": lambda n: math.ceil(n),
    "random_int": random_int, "shuffle": shuffle, "choice": choice,
    "push": push, "pop": pop, "insert": insert, "first": first, "last": last, "map": mapped, "filter": filtered,
    "reduce": reduced, "each": each, "any": any_of, "all": all_of, "find": find, "sort": ordered, "unique": unique,
    "group_by": group_by, "count_by": count_by, "flatten": flatten, "zip": zipped, "enumerate": enumerated,
    "chunk": chunk, "take": take, "drop": drop, "partition": partition, "reverse": reverse, "index_of": index_of,
    "join": join, "copy": copy, "list": lambda vm, items: vm.items(items),
    "keys": keys, "values": values, "items": items, "get": get, "has": has, "remove": remove, "merge": merge,
    "split": split, "contains": contains, "bytes": char_codes, "from_bytes": from_codes, "pretty": pretty,
    "seal": seal, "reveal": reveal, "assert": check, "assert_equal": check_equal, "assert_throws": check_throws,
    "exit": leave, "plain": plain,
}
NEEDS_VM = {"sum", "min", "max", "map", "filter", "reduce", "each", "any", "all", "find", "sort", "unique", "group_by",
            "count_by", "flatten", "zip", "enumerate", "chunk", "take", "drop", "partition", "join", "list", "assert_throws"}
EVIDENCE_TEXT = {"str", "split", "join", "pretty", "from_bytes"}

SEQUENCE = ("first last map filter reduce each any all find sort unique group_by count_by flatten enumerate chunk take drop "
            "partition join list len zip min max sum").split()
METHODS = {
    "string": {
        **{n: FUNCTIONS[n] for n in "len split contains index_of reverse first last take drop bytes list chunk count_by".split()},
        "upper": lambda s: s.upper(), "lower": lambda s: s.lower(), "title": lambda s: s.title(),
        "trim": lambda s, chars=None: s.strip(chars), "replace": replace, "lines": lambda s: s.splitlines(),
        "chars": lambda s: list(s), "starts_with": lambda s, start: s.startswith(start),
        "ends_with": lambda s, end: s.endswith(end), "count": lambda s, part: s.count(part),
        "pad_left": _pad("pad_left", True), "pad_right": _pad("pad_right", False),
        "is_digit": lambda s: s.isascii() and s.isdigit(), "is_alpha": lambda s: s.isalpha(),
        "is_upper": lambda s: s.isupper(), "is_lower": lambda s: s.islower(),
        "to_int": to_int, "to_float": to_float, "is_empty": lambda s: not s,
    },
    "list": {
        **{n: FUNCTIONS[n] for n in SEQUENCE},
        **{n: FUNCTIONS[n] for n in "push pop insert remove reverse index_of contains get copy shuffle choice".split()},
        "is_empty": lambda xs: not xs, "clear": lambda xs: xs.clear(),
        "count": lambda xs, value: sum(equal(x, value) for x in xs),
    },
    "map": {
        **{n: FUNCTIONS[n] for n in "keys values items get has remove merge copy len filter".split()},
        "is_empty": lambda m: not m, "clear": lambda m: m.clear(),
    },
    "generator": {n: FUNCTIONS[n] for n in "map filter reduce each any all find take list join sum sort first".split() if n != "first"},
    "number": {n: FUNCTIONS[n] for n in "abs round floor ceil clamp".split()},
    "sealed": {"reveal": reveal},
}


def _generator_next(vm, generator, otherwise=None):
    """The next value a generator yields, or a fallback when it has finished."""
    return next(generator, otherwise)


FUNCTIONS["next"] = METHODS["generator"]["next"] = _generator_next
NEEDS_VM.add("next")


def install(vm):
    made = {fn: Native(name, fn, vm=name in NEEDS_VM, derive=name in EVIDENCE_TEXT, sealed=True) for name, fn in FUNCTIONS.items()}
    vm.builtins.update({name: made[fn] for name, fn in FUNCTIONS.items()})
    vm.methods = {
        kind: {name: made.get(fn) or Native(name, fn, derive=kind == "string", sealed=True) for name, fn in table.items()}
        for kind, table in METHODS.items()
    }
    # A string method's text result still counts as evidence if the string was.
    for name in ("reverse", "take", "drop"):
        vm.methods["string"][name] = Native(name, FUNCTIONS[name], vm=name in NEEDS_VM, derive=True)
