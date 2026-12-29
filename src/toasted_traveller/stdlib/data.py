"""json, csv, re and time: everyday data handling."""
import csv as _csv
import io
import json as _json
import re as _re
import time as _time
from datetime import datetime, timedelta, timezone

from ..errors import RuntimeErrorTT
from ..values import plain

MAX_TEXT = 20_000_000


def json_parse(text):
    """Turn JSON text into Toast values."""
    try:
        return _json.loads(text)
    except _json.JSONDecodeError as error:
        raise ValueError(f"not valid JSON: {error.msg} at line {error.lineno}, column {error.colno}") from None


def json_text(value, indent=None):
    """Turn a value into JSON text. Sealed values are redacted."""
    return _json.dumps(plain(value), ensure_ascii=False, indent=indent)


def csv_parse(text, header=True, separator=","):
    """Parse CSV text into a list of maps, or of lists when header is false."""
    rows = [row for row in _csv.reader(io.StringIO(text), delimiter=separator) if row]
    if not header:
        return rows
    if not rows:
        return []
    names = rows[0]
    if len(set(names)) != len(names):
        raise ValueError("two columns share a name; parse with header: false")
    return [dict(zip(names, row + [""] * (len(names) - len(row)))) for row in rows[1:]]


def csv_text(rows, separator=","):
    """Turn a list of maps or lists into CSV text."""
    rows, out = plain(rows), io.StringIO(newline="")
    if rows and isinstance(rows[0], dict):
        names = list(dict.fromkeys(k for row in rows for k in row))
        rows = [names, *([row.get(n, "") for n in names] for row in rows)]
    # A leading apostrophe stops spreadsheets running attacker-supplied cells as formulas.
    safe = [["'" + c if isinstance(c, str) and c[:1] in ("=", "+", "-", "@", "\t") else c for c in row] for row in rows]
    _csv.writer(out, delimiter=separator, lineterminator="\n").writerows(safe)
    return out.getvalue()


def _pattern(pattern, flags=""):
    if len(pattern) > 1000:
        raise ValueError("that pattern is too long")
    bits = 0
    for flag in flags:
        if flag not in "ims":
            raise ValueError("flags are i (ignore case), m (multi-line) and s (dot matches newlines)")
        bits |= {"i": _re.I, "m": _re.M, "s": _re.S}[flag]
    try:
        return _re.compile(pattern, bits)
    except _re.error as error:
        raise ValueError(f"bad pattern: {error}") from None


def _found(match):
    return {"text": match.group(0), "start": match.start(), "end": match.end(),
            "groups": list(match.groups()), "names": match.groupdict()}


def re_test(text, pattern, flags=""):
    """Is there a match anywhere in the text?"""
    return bool(_pattern(pattern, flags).search(text))


def re_find(text, pattern, flags=""):
    """The first match as {text, start, end, groups, names}, or null."""
    match = _pattern(pattern, flags).search(text)
    return _found(match) if match else None


def re_find_all(text, pattern, flags=""):
    """Every match, in order."""
    return [_found(m) for m in _pattern(pattern, flags).finditer(text)]


def re_replace(text, pattern, replacement, flags=""):
    """Replace every match. Use \\1 or \\g<name> for groups."""
    try:
        return _pattern(pattern, flags).sub(replacement, text)
    except (_re.error, IndexError) as error:
        raise ValueError(f"bad replacement: {error}") from None


def re_split(text, pattern, flags=""):
    """Split text wherever the pattern matches."""
    return ["" if part is None else part for part in _pattern(pattern, flags).split(text)]


def _moment(value):
    if isinstance(value, bool):
        raise TypeError
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value, timezone.utc)
    try:
        moment = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
    except ValueError:
        raise ValueError(f"cannot read '{value}' as a time; use ISO 8601, such as 2026-12-29T22:00:00Z") from None
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


def time_now():
    """The current time in UTC, as ISO 8601 text."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def time_stamp(value=None):
    """Seconds since 1970, for now or for the given time."""
    return _time.time() if value is None else _moment(value).timestamp()


def time_format(value, layout="%Y-%m-%d %H:%M:%S"):
    """Format a time using strftime codes."""
    return _moment(value).strftime(layout)


def time_add(value, seconds):
    """Move a time forward by a number of seconds."""
    return (_moment(value) + timedelta(seconds=seconds)).isoformat()


def time_between(start, end):
    """Seconds from start to end."""
    return (_moment(end) - _moment(start)).total_seconds()


def time_sleep(seconds):
    """Pause for up to 60 seconds."""
    if not 0 <= seconds <= 60:
        raise ValueError("sleep takes 0 to 60 seconds")
    _time.sleep(seconds)


def fs_functions():
    def read(vm, path):
        """Read a text file. Needs --allow-read."""
        target = vm.policy.path(path, "read")
        if target.stat().st_size > MAX_TEXT:
            raise RuntimeErrorTT(f"{path} is larger than 20 MB", "limit")
        try:
            return target.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            raise RuntimeErrorTT(f"{path} is not UTF-8 text", "value") from None

    def lines(vm, path):
        """Read a text file as a list of lines. Needs --allow-read."""
        return read(vm, path).splitlines()

    def listing(vm, path="."):
        """List the names in a folder. Needs --allow-read."""
        return sorted(p.name + ("/" if p.is_dir() else "") for p in vm.policy.path(path, "read").iterdir())

    def exists(vm, path):
        """Does this file or folder exist? Needs --allow-read."""
        return vm.policy.path(path, "read").exists()

    def write(vm, path, text):
        """Replace a file's contents. Needs --allow-write."""
        if not isinstance(text, str):
            raise RuntimeErrorTT("fs.write needs text", "type", hint="Use json.text(value) or str(value).")
        vm.policy.path(path, "write").write_text(text, encoding="utf-8")
        return len(text)

    def append(vm, path, text):
        """Add to the end of a file. Needs --allow-write."""
        with vm.policy.path(path, "write").open("a", encoding="utf-8") as handle:
            return handle.write(text)

    return {"read": read, "lines": lines, "list": listing, "exists": exists, "write": write, "append": append}
