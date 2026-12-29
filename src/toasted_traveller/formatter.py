"""`toast fmt`: consistent indentation, without touching anything else on the line."""
from .lexer import Lexer

INDENT = "    "


def format_source(source):
    lexer = Lexer(source)
    tokens = [t for t in lexer.scan() if t.kind not in ("NEWLINE", "EOF")]
    by_line = {}
    for token in tokens:
        by_line.setdefault(token.line, []).append(token.kind)
    out, open_brackets, blank = [], [], False
    for number, line in enumerate(source.replace("\r\n", "\n").split("\n"), 1):
        kinds = by_line.get(number, [])
        if number in lexer.inside_string:
            out.append(line)                    # white space here belongs to the string
            level = open_brackets[-1] + 1 if open_brackets else 0
        else:
            # When a string runs on to the next line, trailing white space belongs to it.
            text = line.lstrip() if number + 1 in lexer.inside_string else line.strip()
            if not text:
                if not blank and out:
                    out.append("")
                blank = True
                continue
            closers = 0
            while closers < len(kinds) and kinds[closers] in (")", "]", "}"):
                closers += 1
            if closers:
                level = open_brackets[-min(closers, len(open_brackets))] if open_brackets else 0
            else:
                level = open_brackets[-1] + 1 if open_brackets else 0
                if kinds and kinds[0] in ("|>", ".", "?."):
                    level += 1
            out.append(INDENT * level + text)
        blank = False
        for kind in kinds:
            if kind in ("(", "[", "{"):
                open_brackets.append(level)
            elif kind in (")", "]", "}") and open_brackets:
                open_brackets.pop()
    return "\n".join(out).rstrip("\n") + "\n" if out else ""


def signature(source):
    """What must not change: every token except its position."""
    return [(t.kind, t.value if t.kind != "FSTRING" else [p if isinstance(p, str) else (p[0], p[3]) for p in t.value])
            for t in Lexer(source).scan() if t.kind != "NEWLINE"]
