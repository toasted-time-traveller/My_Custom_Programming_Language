"""Turns Toast source text into tokens."""
from dataclasses import dataclass

from .errors import LexError


@dataclass(slots=True)
class Token:
    kind: str
    value: object
    line: int
    column: int


# `toast` is `let`, `bake` is `fn`. Other domain words (target, scope, finding, within,
# record, test, burn, burnt) are contextual and are recognised by the parser, so they
# remain usable as ordinary names.
KEYWORDS = {
    word: word.upper()
    for word in (
        "let toast const if else while for in fn return true false null and or not break "
        "continue match try catch finally throw import yield is"
    ).split()
}
KEYWORDS["bake"] = "FN"

THREE = ("...", "**=", "//=", "<<=", ">>=")
TWO = ("==", "!=", "<=", ">=", "=>", "|>", "??", "?.", "..", "+=", "-=", "*=", "/=", "%=",
       "**", "//", "<<", ">>")
ONE = "+-*/%(){}[],;=<>.:|&^~"
ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "0": "\0", "e": "\x1b", "\\": "\\", '"': '"', "'": "'"}
# str.isdigit() also accepts characters such as '²' that int() rejects.
DIGITS = frozenset("0123456789")
HEX = frozenset("0123456789abcdefABCDEF")


class Lexer:
    def __init__(self, source, line=1, column=1):
        self.source, self.i, self.line, self.col = source, 0, line, column
        self.tokens = []
        self.inside_string = set()        # lines that begin inside a string

    def peek(self, n=0):
        p = self.i + n
        return self.source[p] if p < len(self.source) else ""

    def advance(self):
        c = self.source[self.i]
        self.i += 1
        if c == "\n":
            self.line += 1
            self.col = 1
        else:
            self.col += 1
        return c

    def skip(self, n):
        for _ in range(n):
            self.advance()

    def add(self, kind, value, line, col):
        self.tokens.append(Token(kind, value, line, col))

    def error(self, message, line=None, col=None, hint=None):
        return LexError(message, line or self.line, col or self.col, hint)

    def scan(self):
        if self.i == 0 and self.source.startswith("#!"):
            while self.peek() not in ("\n", ""):
                self.advance()
        while c := self.peek():
            line, col = self.line, self.col
            if c in " \r\t\ufeff":
                self.advance()
            elif c == "\n":
                self.advance()
                self.add("NEWLINE", "\n", line, col)
            elif c == "#":
                while self.peek() not in ("\n", ""):
                    self.advance()
            elif c in DIGITS:
                self.number(line, col)
            elif c in "\"'":
                self.string(line, col)
            elif c in "fr" and self.peek(1) and self.peek(1) in "\"'":
                self.advance()
                self.string(line, col, prefix=c)
            elif c.isalpha() or c == "_":
                self.identifier(line, col)
            else:
                self.operator(line, col)
        self.add("EOF", None, self.line, self.col)
        return self.tokens

    def operator(self, line, col):
        for size, table in ((3, THREE), (2, TWO), (1, ONE)):
            text = self.source[self.i:self.i + size]
            if text and text in table:
                self.skip(size)
                self.add(text, text, line, col)
                return
        c = self.peek()
        hint = {"!": "Toast spells it 'not'.", "?": "Use '??' for a fallback or 'a if test else b' to choose."}.get(c)
        raise self.error(f"Unexpected character {c!r}", line, col, hint)

    def digits(self, allowed):
        out = []
        while self.peek() and (self.peek() in allowed or (self.peek() == "_" and self.peek(1) and self.peek(1) in allowed)):
            c = self.advance()
            if c != "_":
                out.append(c)
        return "".join(out)

    def number(self, line, col):
        prefix = self.source[self.i:self.i + 2].lower()
        if prefix in ("0x", "0b", "0o"):
            self.skip(2)
            base, allowed = {"0x": (16, HEX), "0b": (2, frozenset("01")), "0o": (8, frozenset("01234567"))}[prefix]
            raw = self.digits(allowed)
            if not raw:
                raise self.error(f"Expected digits after {prefix}", line, col)
            value = int(raw, base)
        else:
            raw, is_float = self.digits(DIGITS), False
            if self.peek() == "." and self.peek(1) in DIGITS:
                self.advance()
                raw += "." + self.digits(DIGITS)
                is_float = True
            if self.peek() in ("e", "E"):
                sign = self.peek(1) in ("+", "-")
                if self.peek(1 + sign) in DIGITS:
                    self.advance()
                    raw += "e" + (self.advance() if sign else "") + self.digits(DIGITS)
                    is_float = True
            if len(raw) > 4000:
                raise self.error("That number literal is too long", line, col)
            value = float(raw) if is_float else int(raw)
        if self.peek().isalnum() or self.peek() == "_":
            raise self.error("Names cannot start with a digit", line, col)
        self.add("NUMBER", value, line, col)

    def identifier(self, line, col):
        start = self.i
        while self.peek().isalnum() or self.peek() == "_":
            self.advance()
        raw = self.source[start:self.i]
        self.add(KEYWORDS.get(raw, "IDENT"), raw, line, col)

    def escape(self):
        line, col = self.line, self.col
        self.advance()
        c = self.advance() if self.peek() else ""
        if c in ESCAPES and c:
            return ESCAPES[c]
        if c in ("x", "u"):
            if c == "u" and self.peek() == "{":
                self.advance()
                raw = ""
                while self.peek() and self.peek() in HEX:
                    raw += self.advance()
                closed = self.peek() == "}"
                if closed:
                    self.advance()
                ok = closed and 0 < len(raw) <= 6 and int(raw, 16) <= 0x10FFFF
            else:
                size = 2 if c == "x" else 4
                raw = self.source[self.i:self.i + size]
                ok = len(raw) == size and all(d in HEX for d in raw)
                if ok:
                    self.skip(size)
            if ok:
                return chr(int(raw, 16))
        raise self.error(f"Unknown escape \\{c}", line, col, r'Write "\\" for a literal backslash, or use a raw string: r"..."')

    def string(self, line, col, prefix=""):
        quote = self.peek()
        if self.source.startswith(quote * 3, self.i):
            quote *= 3
        self.skip(len(quote))
        parts, text = [], []
        while not self.source.startswith(quote, self.i):
            c = self.peek()
            if not c or (c == "\n" and len(quote) == 1 and prefix):
                raise self.error("Unterminated string", line, col, 'Use """...""" for text that spans lines.')
            if c == "\\" and prefix != "r":
                text.append(self.escape())
            elif prefix == "f" and c in "{}":
                if self.peek(1) == c:
                    self.skip(2)
                    text.append(c)
                elif c == "}":
                    raise self.error("Single '}' in an f-string", hint="Write '}}' for a literal brace.")
                else:
                    if text:
                        parts.append("".join(text))
                        text = []
                    parts.append(self.placeholder())
            else:
                text.append(self.advance())
        self.skip(len(quote))
        self.inside_string.update(range(line + 1, self.line + 1))
        if prefix == "f":
            if text:
                parts.append("".join(text))
            self.add("FSTRING", parts, line, col)
        else:
            self.add("STRING", "".join(text), line, col)

    def placeholder(self):
        """Read `{expression:format}`; returns (source, line, column, format)."""
        at = (self.line, self.col)
        self.advance()
        line, col, start = self.line, self.col, self.i
        depth, spec_at = 0, None
        while True:
            c = self.peek()
            if not c:
                raise self.error("Unclosed '{' in an f-string", *at)
            if c in "\"'" and spec_at is None:
                self.advance()
                while self.peek() != c:
                    if not self.peek():
                        raise self.error("Unterminated string in an f-string", *at)
                    if self.peek() == "\\":
                        self.advance()
                    if self.peek():
                        self.advance()
            elif c in "([{":
                depth += 1
            elif c in ")]" or (c == "}" and depth):
                depth -= 1
            elif c == "}":
                break
            elif c == ":" and not depth and spec_at is None:
                spec_at = self.i
            self.advance()
        source = self.source[start:spec_at if spec_at is not None else self.i]
        spec = self.source[spec_at + 1:self.i] if spec_at is not None else ""
        self.advance()
        if not source.strip():
            raise self.error("Empty '{}' in an f-string", *at, hint="Write '{{' for a literal brace.")
        return (source, line, col, spec)
