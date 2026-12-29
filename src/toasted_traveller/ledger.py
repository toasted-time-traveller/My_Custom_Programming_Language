"""The evidence ledger: every tool call a program made, and a hash of what came back.

Entries form a hash chain. Changing, removing or reordering one breaks every later hash.
That makes edits evident only to someone who holds an earlier copy of the final hash:
whoever controls the whole file can always rebuild the chain.
"""
import hashlib
import json
from datetime import datetime, timezone

from .values import Sealed, plain, stringify, traced

FIELDS = ("id", "time", "tool", "arguments", "line", "scope", "live", "outcome", "sha256", "previous")


def fingerprint(value):
    return hashlib.sha256(json.dumps(plain(value), sort_keys=True, ensure_ascii=False).encode("utf-8", "surrogatepass")).hexdigest()


def chain_hash(entry):
    return hashlib.sha256(json.dumps({k: entry[k] for k in FIELDS}, sort_keys=True).encode()).hexdigest()


class Ledger:
    def __init__(self):
        self.entries = []

    def capture(self, vm, fn, args, kwargs, result):
        """Log one call and return its result, marked with the new entry's id."""
        frame = vm.frames[-1] if vm.frames else None
        shown = []
        for value in (*args, *(f"{k}={stringify(v)}" for k, v in (kwargs or {}).items())):
            text = "<sealed>" if isinstance(value, Sealed) else stringify(value)
            shown.append(text if len(text) <= 160 else text[:157] + "...")
        entry = {
            "id": f"E{len(self.entries) + 1}",
            "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "tool": fn.name,
            "arguments": shown,
            "line": frame.code.positions[max(0, frame.ip - 1)][0] if frame else 0,
            "scope": vm.scope.name if fn.live and vm.scope else None,
            "live": fn.live,
            "outcome": "failed: " + result["error"] if isinstance(result, dict) and "error" in result and fn.live else "ok",
            "sha256": fingerprint(result),
            "previous": self.entries[-1]["hash"] if self.entries else "0" * 64,
        }
        entry["hash"] = chain_hash(entry)
        self.entries.append(entry)
        return traced(result, frozenset((entry["id"],)))

    def cite(self, ids):
        """Short references for the entries a finding rests on."""
        order = {entry["id"]: entry for entry in self.entries}
        return [{k: order[i][k] for k in ("id", "tool", "time", "sha256")} for i in sorted(ids, key=lambda x: int(x[1:])) if i in order]


def verify(entries):
    """Recompute the chain. Returns the id of the first bad entry, or None."""
    previous = "0" * 64
    for entry in entries:
        try:
            if entry["previous"] != previous or chain_hash(entry) != entry["hash"]:
                return entry["id"]
        except KeyError:
            return str(entry.get("id", "?"))
        previous = entry["hash"]
    return None
