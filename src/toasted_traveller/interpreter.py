"""The Toast interpreter: the VM plus built-ins, declarations, imports and session state."""
from __future__ import annotations

import json
import math
from pathlib import Path

from . import core, jokes, stdlib
from .compiler import Compiler
from .errors import RuntimeErrorTT, ToastedError
from .ledger import Ledger, verify
from .lexer import Lexer
from .native import Native
from .parser import Parser
from .policy import Policy
from .values import Module, Sealed, describe, origins, plain, stringify
from .vm import VM, Globals

DEFAULT_STEPS = 5_000_000
SECRETS = {
    "crumb": "A crumb is never just a crumb. Follow the trail.",
    "42": "The answer is 42. The question is still buffering.",
    "tea": "Tea.exe loaded. Problems temporarily deferred.",
    "traveller": "You are not lost. You are between checkpoints.",
    "toast": "The toast was sentient. It chose the butter.",
    "butter": "Both sides. Always both sides.",
    "root": "uid=0(baker) gid=0(baker) groups=0(baker),418(teapot)",
    "sudo": "This incident will be reported to the breadbox.",
}
HINTS = {
    "cube": "Use face turns U R F D L B. A turn followed by its inverse cancels.",
    "crypto": "ROT13 is its own inverse. Try crypto.rot(text, 13).",
    "logic": "Split a complicated condition into named boolean values.",
    "pentest": 'Use pentest.scan("training-web"); this is a local simulation and sends no packets.',
    "scope": 'Declare scope "lab" { ... }, then put live calls inside within scope "lab" { ... }.',
}


class Interpreter(VM):
    def __init__(self, output=print, max_steps=DEFAULT_STEPS, trace=False, policy=None, args=(), reader=None):
        super().__init__(max_steps)
        self.output = output
        self.reader = reader or input
        self.policy = policy or Policy()
        self.args = [str(a) for a in args]
        self.records, self.findings, self.tests, self.modules, self.loading = {}, [], [], {}, []
        self.ledger = Ledger()
        self.debug = False
        self.journal, self.achievements = [], set()
        self.challenge_score, self.completed_challenges, self.nightmare_mode = 0, set(), False
        self.journal_path = Path(".toast-journal.json")
        self._load_journal()
        core.install(self)
        self._builtins()
        self.trace = trace

    # --- running programs ----------------------------------------------------
    @property
    def trace(self):
        return self._trace

    @trace.setter
    def trace(self, on):
        self._trace = bool(on)
        if on:
            self.hook = lambda vm, frame, kind, line, column: vm.output(f"[trace] {kind} @ {line}:{column}")
        elif not self.debug:
            self.hook = None

    def compile(self, tree, filename="<source>", globals_=None, echo=False, uses_trace=False):
        space = globals_ or self.globals
        compiler = Compiler(filename, debug=self.trace or self.debug or uses_trace, constants=space.constants)
        return compiler.compile(tree, echo)

    def run(self, tree, filename="<source>", echo=False, uses_trace=False):
        """Run a parsed program in this session. The step budget starts afresh."""
        self.steps = 0
        self.frames.clear()
        return self.run_code(self.compile(tree, filename, echo=echo, uses_trace=uses_trace), self.globals)

    def run_source(self, source, filename="<source>", echo=False):
        try:
            tokens = Lexer(source).scan()
            uses_trace = any(t.kind == "IDENT" and t.value == "trace" for t in tokens)
            return self.run(Parser(tokens).parse(), filename, echo, uses_trace)
        except RecursionError:
            raise ToastedError("Source is nested too deeply") from None

    def import_file(self, path, importer):
        if not path.endswith(".toast"):
            raise RuntimeErrorTT(f"Only .toast files can be imported, not '{path}'", "import")
        folder = Path(importer).parent if Path(importer).suffix == ".toast" else Path(".")
        file = (folder / path).resolve()
        if file in self.modules:
            return self.modules[file]
        if file in self.loading:
            chain = " -> ".join(p.name for p in (*self.loading, file))
            raise RuntimeErrorTT(f"These files import each other: {chain}", "import")
        try:
            source = file.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as error:
            raise RuntimeErrorTT(f"Cannot import '{path}': {getattr(error, 'strerror', None) or error}", "import") from None
        self.loading.append(file)
        shown = str(folder / path)
        space, tests = Globals(self.builtins, file.stem), self.tests
        self.tests = []                          # only the main file's tests are run
        try:
            code = self.compile(Parser(Lexer(source).scan()).parse(), shown, space)
            self.run_code(code, space)
        except ToastedError as error:
            if not hasattr(error, "filename"):
                error.filename = shown
            error.source = source if error.filename == shown else getattr(error, "source", None)
            raise
        finally:
            self.loading.pop()
            self.tests = tests
        module = Module(file.stem, {k: v for k, v in space.values.items() if not k.startswith("_")})
        self.modules[file] = module
        return module

    # --- target, scope, assessment and finding ---------------------------------
    PROPERTIES = {
        "target": {"address", "description"},
        "scope": {"allow", "allowed", "deny", "denied", "authorised", "notes", "domains", "expires", "max_requests", "rate"},
        "assessment": {"target", "scope", "notes"},
        "finding": {"severity", "category", "description", "evidence", "remediation", "confidence", "status", "cvss", "assessment"},
    }

    def declare(self, kind, name, given, space):
        from .vm import nearest
        for key in given:
            if key not in self.PROPERTIES[kind]:
                raise RuntimeErrorTT(f"A {kind} has no '{key}' property", "value", hint=nearest(key, sorted(self.PROPERTIES[kind])))
        try:
            record, message = getattr(self, "_declare_" + kind)(name, given)
        except ToastedError:
            raise
        except (ValueError, KeyError) as error:
            raise RuntimeErrorTT(str(error.args[0] if error.args else error), "security") from error
        self.records[kind, name] = record
        space.values[f"{kind}_{name}"] = record
        space.values[f"last_{kind}"] = record
        # The bare name is a convenience, and must not hide a built-in such as print.
        if kind in ("target", "scope") and name not in self.builtins and name not in space.constants:
            space.values[name] = record
        self.output(message)

    def _declare_target(self, name, given):
        from . import security
        if "address" not in given:
            raise RuntimeErrorTT(f"Target {name!r} requires an address property", "value")
        record = security.target(name, given["address"], given.get("description", ""))
        return record, f"[toast] Target registered: {name} ({record['address']})"

    def _declare_scope(self, name, given):
        from . import security
        record = security.scope(name, given.get("allow", given.get("allowed")), given.get("authorised", False),
                                given.get("notes", ""), given.get("deny", given.get("denied", [])), given.get("domains"),
                                given.get("expires"), given.get("max_requests"), given.get("rate"))
        extra = f", {len(record['domains'])} domains" if record["domains"] else ""
        return record, (f"[toast] Scope registered: {name} ({len(record['allowed'])} allow entries, "
                        f"{len(record['denied'])} deny entries{extra})")

    def _lookup(self, kind, name):
        record = self.records.get((kind, name))
        if record is None:
            # Records built with security.target() or security.scope() can be named too.
            record = self.globals.values.get(name)
        if not isinstance(record, dict) or record.get("kind") != kind.title():
            raise RuntimeErrorTT(f"Assessment references an unknown {kind}: '{name}'", "name")
        return record

    def _declare_assessment(self, name, given):
        from . import security
        for key in ("target", "scope"):
            if not isinstance(given.get(key), str):
                raise RuntimeErrorTT("Assessment requires quoted target and scope names", "value")
        record = security.create_assessment(name, plain(self._lookup("target", given["target"])),
                                            plain(self._lookup("scope", given["scope"])), given.get("notes", ""))
        return record, f"[toast] Assessment created: {name} [{record['id']}]"

    def _declare_finding(self, name, given):
        from .security_core.models import Finding
        from .stdlib.security import cvss_score
        score = cvss_score(given["cvss"]) if "cvss" in given else None
        severity = given.get("severity") or (score and score["severity"])
        if not severity:
            raise RuntimeErrorTT(f"Finding {name!r} needs a severity or a cvss vector", "value")
        evidence = given.get("evidence")
        record = Finding(name, severity, given.get("category", "general"), given.get("description", ""), plain(evidence),
                         given.get("remediation", ""), given.get("confidence", "unknown"), given.get("status", "open")).to_dict()
        record["sources"] = self.ledger.cite(origins(evidence) | origins(given.get("description", "")))
        if score:
            record["cvss"] = score
        self.findings.append(record)
        if "assessment" in given:
            from . import security
            security.add_assessment_finding(given["assessment"], record)
        cited = f" (cites {', '.join(s['id'] for s in record['sources'])})" if record["sources"] else ""
        return record, f"[toast] Finding logged: {record['severity'].upper()} {name}{cited}"

    # --- built-ins that need the session ----------------------------------------
    def _load_journal(self):
        try:
            data = json.loads(self.journal_path.read_text(encoding="utf-8"))
            self.journal = [str(x) for x in data.get("journal", [])]
            self.achievements = {str(x) for x in data.get("achievements", [])}
        except (OSError, ValueError, TypeError, AttributeError):
            pass

    def _builtins(self):
        library = stdlib.natives()

        def show(*values):
            """Print values, separated by spaces."""
            self.output(" ".join(stringify(v) for v in values))

        def backwards(*values):
            """You have found the backwards baker."""
            self.output(" ".join(stringify(v) for v in values)[::-1])
            self.achievements.add("backwards-baker")

        def unwrap(value):
            """Reverse some text."""
            return stringify(value)[::-1]

        def secret(key=""):
            """Some words open doors."""
            key = stringify(key).lower()
            if key in SECRETS:
                self.achievements.add("secret-finder")
                return SECRETS[key]
            return "No secret crumb here. Keep exploring."

        def crumb(entry):
            """Add a line to the Traveller's Journal."""
            self.journal.append(stringify(entry))
            return len(self.journal)

        def save_journal():
            """Write the journal to .toast-journal.json in the current folder."""
            try:
                self.journal_path.write_text(json.dumps({"journal": self.journal, "achievements": sorted(self.achievements)}, indent=2), encoding="utf-8")
            except OSError as error:
                raise RuntimeErrorTT(f"Could not save journal: {error}", "io") from None
            return "Journal saved."

        def award(name):
            """Unlock an achievement."""
            self.achievements.add(stringify(name))
            return sorted(self.achievements)

        def discard(name):
            """Forget a global variable."""
            return self.globals.values.pop(stringify(name), None) is not None

        def trace():
            """Turn the execution trace on or off."""
            self.trace = not self.trace
            return self.trace

        def ask(prompt=""):
            """Ask the person running the program for a line of text."""
            try:
                return self.reader(stringify(prompt))
            except EOFError:
                return None

        def ask_secret(prompt="Secret: "):
            """Ask for a secret without showing it. The answer is sealed."""
            import getpass
            return Sealed(getpass.getpass(stringify(prompt)))

        def env(name):
            """Read an environment variable, sealed. Needs --allow-env."""
            value = self.policy.environment(stringify(name))
            return None if value is None else Sealed(value)

        def brew(drink="coffee"):
            """Attempt to brew a drink."""
            if stringify(drink).lower() == "tea":
                return "Tea.exe loaded. Problems temporarily deferred."
            raise RuntimeErrorTT(f"418: I am a toaster, not a teapot. No {stringify(drink)} here", "teapot")

        def origin(value):
            """The ledger entries this value came from."""
            return self.ledger.cite(origins(value))

        def hint(topic=""):
            """A nudge about a topic."""
            return HINTS.get(stringify(topic).lower(), "Try help() or inspect the module names.")

        flat = {
            "sqrt": math.sqrt, "factorial": stdlib.safe_factorial, "is_prime": stdlib.is_prime, "factors": stdlib.factors,
            "rot": stdlib.rot, "caesar": stdlib.caesar, "hash": stdlib.sha256, "to_hex": stdlib.hex_encode,
            "from_hex": stdlib.hex_decode, "to_binary": stdlib.binary_encode, "from_binary": stdlib.binary_decode,
            "morse": stdlib.morse, "morse_decode": stdlib.morse_decode, "cube_check": stdlib.cube_apply,
            "cube_apply": stdlib.cube_apply, "scan_lab": stdlib.lab_scan,
            "port_status": lambda port: stdlib.lab_port("training-web", port),
            "encode": unwrap, "decode": unwrap, "unwrap": unwrap, "print": show, "tnirp": backwards, "secret": secret,
            "easter_egg": secret, "tea": lambda: brew("tea"), "brew": brew, "fortune": jokes.fortune, "crumb": crumb,
            "crumbs": lambda: self.journal[:], "journal": lambda: self.journal[:], "save_journal": save_journal,
            "award": award, "achievements": lambda: sorted(self.achievements), "taste": self.builtins["type"].fn,
            "discard": discard, "trace": trace, "hint": hint, "help": self.help, "input": ask, "input_secret": ask_secret,
            "env": env, "args": lambda: self.args[:], "origin": origin, "findings": lambda: self.findings[:],
        }
        derived = {"rot", "caesar", "to_hex", "from_hex", "unwrap", "encode", "decode"}
        shows = {"print", "tnirp", "help"}
        for name, fn in flat.items():
            self.builtins[name] = Native(name, fn, derive=name in derived, sealed=name in shows)

        def submit(challenge_id, answer):
            """Answer a challenge."""
            result = stdlib.lab_submit(challenge_id, answer)
            if result["correct"] and challenge_id not in self.completed_challenges:
                self.completed_challenges.add(challenge_id)
                result["points_awarded"] *= 2 if self.nightmare_mode else 1
                self.challenge_score += result["points_awarded"]
                self.achievements.add("lab-graduate")
            elif result["correct"]:
                result.update(points_awarded=0, message="Already completed — no extra points.")
            result.update(total_score=self.challenge_score, completed=sorted(self.completed_challenges))
            return result

        def nightmare():
            """Double the rewards for the brave."""
            self.nightmare_mode = True
            self.achievements.add("nightmare-awakened")
            return "Nightmare mode enabled. Advanced challenge rewards are doubled."

        def ledger_entries():
            """Every evidence entry so far."""
            return [dict(entry) for entry in self.ledger.entries]

        def ledger_verify():
            """Recompute the hash chain; true if nothing was altered."""
            return verify(self.ledger.entries) is None

        def run_report(style="md", title="Toast security report"):
            """This run's findings and evidence, as md, html, json or sarif."""
            from .security_core.run_report import render
            return render(self, style, title)

        for module, members in {
            "pentest": {"submit": submit, "score": lambda: self.challenge_score, "completed": lambda: sorted(self.completed_challenges),
                        "oracle": stdlib.oracle_hint, "nightmare": nightmare,
                        "labyrinth": lambda: [x for x in stdlib.labyrinth_order() if x not in self.completed_challenges]},
            "ledger": {"entries": ledger_entries, "verify": ledger_verify},
            "security": {"run_report": run_report},
        }.items():
            library.setdefault(module, {}).update({n: Native(f"{module}.{n}", fn) for n, fn in members.items()})
        for module, members in library.items():
            self.builtins[module] = Module(module, members)
        self.modules_by_name = library

    def help(self, topic=None):
        """Explain a function or module, or list everything."""
        if topic is None:
            modules = ", ".join(sorted(self.modules_by_name))
            return ("Toast: a security language with a sense of humour.\n"
                    "Basics:  let, const, fn, if, while, for, match, try, record, import, f\"{x}\", x |> f\n"
                    "Security: target, scope, within scope, finding, seal(), origin()\n"
                    f"Modules: {modules}\n"
                    "Try help(crypto), help(sort) or help(\"scope\").")
        if isinstance(topic, str) and topic in HINTS:
            return HINTS[topic]
        if isinstance(topic, str):
            topic = self.builtins.get(topic, topic)
        if isinstance(topic, Module):
            rows = [m.signature() + ("  " + m.doc.splitlines()[0] if m.doc else "") if isinstance(m, Native) else f"{topic.name}.{n}"
                    for n, m in topic.items()]
            return "\n".join(rows)
        if isinstance(topic, Native):
            return topic.signature() + ("\n" + topic.doc if topic.doc else "") + ("\nNeeds a 'within scope' block." if topic.live else "")
        return f"Nothing to say about {describe(topic)}."
