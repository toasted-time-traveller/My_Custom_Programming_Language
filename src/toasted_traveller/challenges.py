"""Challenges you solve by writing Toast. Each checks a `solve` function you supply."""
import json
import os
from pathlib import Path

from .errors import ToastedError
from .interpreter import Interpreter
from .policy import Policy
from .values import equal, stringify

CHALLENGES = {
    "warm-crumbs": {
        "title": "Warm Crumbs", "level": "beginner", "takes": "text",
        "story": "The baker hid a message by reversing it and swapping upper and lower case. Undo both.",
        "hint": "You need to look at one character at a time: text.chars()",
        "cases": [[["OLLEh"], "Hello"], [["TSAOt"], "Toast"], [[""], ""], [["!2 bA"], "aB 2!"]],
    },
    "open-sesame": {
        "title": "Open Sesame Seed Bun", "level": "beginner", "takes": "lines",
        "story": "Each line looks like '22/tcp open ssh'. Return the port numbers that are open, smallest first.",
        "hint": "split() a line, check the second word, and remember that '80' is text until you say otherwise.",
        "cases": [[[["443/tcp open https", "22/tcp open ssh", "80/tcp closed http"]], [22, 443]], [[[]], []],
                  [[["8080/tcp filtered http-proxy", "53/udp open domain", "9/tcp open discard"]], [9, 53]]],
    },
    "burnt-logins": {
        "title": "Burnt Logins", "level": "beginner", "takes": "events",
        "story": "Each event is {ip, ok}. Return the IPs with 3 or more failures and no success at all, in alphabetical order.",
        "hint": "group_by(\"ip\") does most of the work.",
        "cases": [[[[{"ip": "10.0.0.9", "ok": False}] * 3 + [{"ip": "10.0.0.1", "ok": False}, {"ip": "10.0.0.1", "ok": True}]], ["10.0.0.9"]],
                  [[[]], []],
                  [[[{"ip": "b", "ok": False}] * 4 + [{"ip": "a", "ok": False}] * 3 + [{"ip": "c", "ok": False}] * 5 + [{"ip": "c", "ok": True}]], ["a", "b"]]],
    },
    "caesar-salad": {
        "title": "Caesar Salad Sandwich", "level": "intermediate", "takes": "text, crib",
        "story": "A Caesar-shifted message is known to contain the word `crib`. Return the decoded message.",
        "hint": "There are only 26 shifts. Try them all.",
        "cases": [[["Khoor, zruog!", "world"], "Hello, world!"], [["Gur gbnfg vf ernql", "toast"], "The toast is ready"],
                  [["plain butter", "butter"], "plain butter"]],
    },
    "single-byte": {
        "title": "Single-Byte Marmalade", "level": "intermediate", "takes": "codes",
        "story": "`codes` is a list of bytes, each XORed with the same unknown byte. The original text begins with 'toast{'. Return it.",
        "hint": "You know what the first byte should be, so you can work out the key. ^ is XOR.",
        "cases": [[[[b ^ 0x42 for b in b"toast{jam}"]], "toast{jam}"], [[[b ^ 0xA7 for b in b"toast{xor_is_not_encryption}"]], "toast{xor_is_not_encryption}"]],
    },
    "neighbours": {
        "title": "Nosy Neighbours", "level": "intermediate", "takes": "cidr, ip",
        "story": "Is the IPv4 address inside the CIDR range? Do it with bits: the `net` module is out for lunch.",
        "hint": "Turn an address into one number, then compare the top bits using >>.",
        "forbid": ["net"],
        "cases": [[["192.0.2.0/24", "192.0.2.77"], True], [["192.0.2.0/25", "192.0.2.200"], False],
                  [["10.0.0.0/8", "11.0.0.1"], False], [["0.0.0.0/0", "203.0.113.9"], True], [["198.51.100.7/32", "198.51.100.7"], True]],
    },
    "none-shall-pass": {
        "title": "None Shall Pass", "level": "advanced", "takes": "tokens",
        "story": "Return the positions of the JWTs a careless server might accept unsigned: algorithm 'none' in any capitalisation, or an empty signature.",
        "hint": "jwt.inspect(token).header.alg is one half. The other half is what follows the last dot.",
        "cases": [[[["eyJhbGciOiJIUzI1NiJ9.eyJhIjoxfQ.c2ln", "eyJhbGciOiJub25lIn0.eyJhIjoxfQ.", "eyJhbGciOiJOb25FIn0.eyJhIjoxfQ.c2ln",
                     "eyJhbGciOiJSUzI1NiJ9.eyJhIjoxfQ."]], [1, 2, 3]], [[[]], []]],
    },
    "crumb-trail": {
        "title": "The Crumb Trail", "level": "advanced", "takes": "routes, start, goal",
        "story": "`routes` maps each host to the hosts it can reach. Return the shortest path from start to goal as a list, or null if the walls hold.",
        "hint": "Breadth-first: keep a queue of paths, not hosts.",
        "cases": [[[{"laptop": ["wifi"], "wifi": ["printer", "nas"], "printer": ["dc"], "nas": ["backup"], "backup": ["dc"], "dc": []}, "laptop", "dc"],
                   ["laptop", "wifi", "printer", "dc"]],
                  [[{"dmz": ["web"], "web": ["dmz"], "vault": []}, "dmz", "vault"], None], [[{"a": ["a"]}, "a", "a"], ["a"]]],
    },
}


def _progress_file():
    return Path(os.environ.get("TOAST_HOME", Path.home() / ".toast")).expanduser() / "challenges.json"


def progress():
    try:
        return [x for x in json.loads(_progress_file().read_text()) if x in CHALLENGES]
    except (OSError, ValueError, TypeError):
        return []


def check(name, source, filename):
    """Returns (passed, message)."""
    challenge = CHALLENGES[name]
    vm = Interpreter(output=lambda text: None, policy=Policy(network=False), reader=lambda prompt: "")
    for module in challenge.get("forbid", ()):
        vm.builtins.pop(module)
    vm.run_source(source, filename)
    solve = vm.globals.values.get("solve")
    if solve is None:
        return False, f"{filename} does not define fn solve({challenge['takes']})"
    for i, (args, wanted) in enumerate(challenge["cases"], 1):
        args = json.loads(json.dumps(args))
        shown = ", ".join(stringify(a, True) for a in args)
        vm.steps = 0
        try:
            actual = vm.call(solve, *args)
        except ToastedError as error:
            return False, f"Case {i}: solve({shown}) burnt: {error}"
        if not equal(actual, wanted):
            return False, f"Case {i}: solve({shown})\n  gave   {stringify(actual, True)}\n  wanted {stringify(wanted, True)}"
    done = sorted({*progress(), name})
    try:
        _progress_file().parent.mkdir(parents=True, exist_ok=True)
        _progress_file().write_text(json.dumps(done))
    except OSError:
        pass
    return True, f"Golden brown. {challenge['title']} solved ({len(done)} of {len(CHALLENGES)})."


def main(args):
    if not args or args[0] == "list":
        done = progress()
        for name, c in CHALLENGES.items():
            print(f"{'[x]' if name in done else '[ ]'} {name:16} {c['level']:13} {c['title']}")
        print("\ntoast challenge show NAME, then toast challenge check NAME your_file.toast")
        return 0
    action, name = args[0], args[1] if len(args) > 1 else ""
    if action not in ("show", "hint", "check") or name not in CHALLENGES or (action == "check" and len(args) != 3):
        print("Usage: toast challenge [list | show NAME | hint NAME | check NAME FILE]")
        return 2
    c = CHALLENGES[name]
    if action == "hint":
        print(c["hint"])
    elif action == "show":
        args_, wanted = c["cases"][0]
        print(f"{c['title']} ({c['level']})\n\n{c['story']}\n\nWrite:    fn solve({c['takes']}) {{ ... }}")
        print(f"Example:  solve({', '.join(stringify(a, True) for a in args_)})  gives  {stringify(wanted, True)}")
    else:
        source = Path(args[2]).read_text(encoding="utf-8")
        try:
            passed, message = check(name, source, args[2])
        except ToastedError as error:
            from .jokes import render
            print(render(error, source, args[2]))
            return 1
        print(message)
        return 0 if passed else 1
    return 0
