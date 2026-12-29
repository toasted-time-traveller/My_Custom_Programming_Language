"""Toast's sense of humour. Purely decorative: nothing here changes what a program does.

Turn it off with --plain or TOAST_PLAIN=1; errors then print as one tidy line.
"""
import os
import random
import zlib

QUIPS = {
    "syntax": ("The recipe is missing a step.", "Toast can read. This, however, was not Toast.",
               "Somewhere, a parser is quietly weeping into its butter."),
    "name": ("Nobody by that name works at this bakery.", "Checked the bread bin. It is not in there."),
    "type": ("You cannot spread that on toast.", "Wrong topping."),
    "index": ("You have sliced past the end of the loaf.", "That slice does not exist."),
    "key": ("That jar is not on the shelf.", "Looked in every cupboard."),
    "scope": ("Stay inside the crust.", "Get it in writing, then get it in scope.",
              "The best tool in the kit is permission."),
    "permission": ("That cupboard is locked, and Toast does not pick locks without a letter.",),
    "limit": ("The smoke alarm has gone off.", "This has been in the toaster rather a long time."),
    "math": ("The numbers have gone soggy.",),
    "match": ("None of the slots fit this slice.",),
    "assert": ("The toast landed butter side down.",),
    "sealed": ("The jam jar stays shut.",),
    "network": ("The delivery van did not make it.",),
    "user": ("You threw it. Toast merely failed to catch it.",),
    "other": ("Well, that is burnt.", "Scrape off the black bits and try again.", "Crumbs."),
}
FORTUNES = (
    "Today's forecast: scattered crumbs with a chance of root.",
    "A scope without an expiry date is a promise nobody remembers making.",
    "The password was on the monitor. The password is always on the monitor.",
    "There is no cloud. It is just someone else's toaster.",
    "Trust, but verify. Then verify the thing you verified with.",
    "He who scans without permission reports to a different kind of cell.",
    "A finding without evidence is a rumour with a severity rating.",
    "The S in IoT stands for security. So does the S in toast.",
    "Every port tells a story. Port 23 tells a tragedy.",
    "Always butter both sides of the trust boundary.",
    "It is not a bug. It is artisanal behaviour.",
    "Defence in depth: bread, butter, jam, plate, napkin.",
    "Rotate your keys, your tyres and your toast.",
    "The logs will remember, even if you do not.",
)
GREETINGS = (
    "Fresh out of the toaster.", "The kettle is on.", "Bring your own butter.", "Now with fewer crumbs in the parser.",
    "Permission first, packets second.",
)


def quiet():
    return os.environ.get("TOAST_PLAIN", "") not in ("", "0")


def quip(kind, message):
    """The same error always gets the same joke, so output stays reproducible."""
    options = QUIPS.get(kind, QUIPS["other"])
    return options[zlib.crc32(message.encode("utf-8", "replace")) % len(options)]


def fortune():
    return random.choice(FORTUNES)


def greeting():
    return random.choice(GREETINGS)


def render(error, source=None, filename=None, plain=None):
    """Format an error for a person: where, what, why, and one bad joke."""
    from .errors import LexError, ParseError, RuntimeErrorTT
    filename = getattr(error, "filename", None) or filename or "<source>"
    if quiet() if plain is None else plain:
        return f"{filename}: {error}" + (f" ({error.hint})" if error.hint else "")
    kind = "syntax" if isinstance(error, (LexError, ParseError)) else getattr(error, "kind", "other")
    where = f"{filename}:{error.line}:{error.column}" if error.line else filename
    lines = [f"Burnt at {where}", f"  {error.message}"]
    text = (source or "").split("\n")
    if source and 0 < error.line <= len(text):
        row = text[error.line - 1].rstrip("\r")
        start = max(0, error.column - 60)
        shown = row[start:start + 100].replace("\t", " ")
        gutter = f"{error.line:>5} | "
        lines += ["", gutter + shown, " " * (len(gutter) - 2) + "| " + " " * (error.column - 1 - start) + "^"]
    if error.hint:
        lines += ["", f"  Hint: {error.hint}"]
    trace = getattr(error, "trace", [])
    if isinstance(error, RuntimeErrorTT) and len(trace) > 1:
        lines += ["", "  How it got there:"]
        shown = trace[-8:]
        if len(trace) > 8:
            lines.append(f"    ... {len(trace) - 8} earlier calls")
        lines += [f"    {name}, {file}:{line}" for name, file, line in shown]
    lines += ["", f"  {quip(kind, error.message)}"]
    return "\n".join(lines)
