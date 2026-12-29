"""Python functions that Toast programs can call."""
import inspect


class Native:
    """A built-in function.

    vm       the function receives the interpreter as its first argument
    live     it can touch the network, so it may only run inside a `within scope` block
    source   its results are evidence: they are logged and remember where they came from
    derive   results built from evidence remember that evidence too
    sealed   it may receive sealed values
    """
    __slots__ = ("name", "fn", "vm", "live", "source", "derive", "sealed", "low", "high", "names", "doc")

    def __init__(self, name, fn, vm=False, live=False, source=False, derive=False, sealed=False):
        self.name, self.fn = name, fn
        self.vm, self.live, self.source, self.derive, self.sealed = vm, live, source, derive, sealed
        self.doc = inspect.getdoc(fn) if getattr(fn, "__doc__", None) else ""
        try:
            params = list(inspect.signature(fn).parameters.values())[1 if vm else 0:]
        except (TypeError, ValueError):
            params = None
        if params is None:
            self.low, self.high, self.names = 0, None, ()
            return
        positional = [p for p in params if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)]
        self.low = sum(p.default is p.empty for p in positional)
        self.high = None if any(p.kind is p.VAR_POSITIONAL for p in params) else len(positional)
        self.names = tuple(p.name for p in params if p.kind not in (p.VAR_POSITIONAL, p.POSITIONAL_ONLY))

    def __call__(self, *args, **kwargs):
        return self.fn(*args, **kwargs)

    def __repr__(self):
        return f"<builtin {self.name}>"

    def signature(self):
        names = [n if i < self.low else n + "?" for i, n in enumerate(self.names)]
        return f"{self.name}({', '.join(names) if names else '...' if self.high is None else ''})"


def expected(low, high):
    if high is None:
        return f"at least {low} argument{'s' * (low != 1)}"
    if low == high:
        return f"{low} argument{'s' * (low != 1)}" if low else "no arguments"
    return f"{low} to {high} arguments"
