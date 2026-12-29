"""The `toast` command."""
import argparse
import json
import sys
from pathlib import Path

from . import __version__, jokes
from .errors import ExitProgram, ToastedError
from .interpreter import DEFAULT_STEPS, Interpreter
from .policy import Policy
from .repl import open_brackets, repl  # noqa: F401  (open_brackets is part of the module's API)

VERSION = __version__
USAGE = """toast                         start the interactive prompt
toast FILE [-- ARGS]          run a program
toast check FILE...           find mistakes without running anything
toast test [FILE|DIR]...      run test blocks (*_test.toast in folders)
toast fmt [--check] FILE...   fix indentation
toast debug FILE              step through a program
toast dis FILE                show the bytecode
toast challenge               puzzles you solve by writing Toast
toast assessments ...         saved assessments
toast ledger FILE             verify the evidence ledger in a JSON report
toast doctor                  which external tools are installed
toast fortune                 wisdom, of a sort"""


def execute(source, vm=None, filename="<source>"):
    """Run source text in a session and return the session."""
    vm = vm or Interpreter()
    vm.run_source(source, filename)
    return vm


def build_parser():
    p = argparse.ArgumentParser(prog="toast", description="Toasted Traveller: a security language with a sense of humour.",
                                epilog=USAGE, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("file", nargs="?", help="a .toast file; omit for the interactive prompt")
    p.add_argument("--version", action="version", version=f"toasted-traveller {VERSION}")
    p.add_argument("--trace", action="store_true", help="show each statement as it runs")
    p.add_argument("--max-steps", type=int, default=DEFAULT_STEPS, help=f"limit on calls and loop turns; 0 for none (default {DEFAULT_STEPS:,})")
    p.add_argument("--no-network", action="store_true", help="refuse every live call, even inside a scope")
    p.add_argument("--allow-read", action="append", default=[], metavar="PATH", help="let fs.read see this file or folder")
    p.add_argument("--allow-write", action="append", default=[], metavar="PATH", help="let fs.write change this file or folder")
    p.add_argument("--allow-env", action="append", default=[], metavar="NAME", help="let env() read this variable")
    p.add_argument("--report", action="append", default=[], metavar="FILE", help="save findings and evidence as .md, .html, .json or .sarif")
    p.add_argument("--plain", action="store_true", help="one-line errors, no jokes")
    return p


def fail(message):
    print(f"toast: {message}", file=sys.stderr)
    return 1


def read(path):
    try:
        return Path(path).read_text(encoding="utf-8")
    except UnicodeDecodeError:
        raise OSError(0, "not UTF-8 text", str(path)) from None


def show_error(error, source, filename, plain=None):
    print(jokes.render(error, getattr(error, "source", None) or (source if getattr(error, "filename", filename) == filename else None),
                       filename, plain=True if plain else None), file=sys.stderr)


def save_reports(vm, paths, name):
    from .security_core.run_report import render
    for path in paths:
        style = Path(path).suffix.lstrip(".").lower() or "md"
        Path(path).write_text(render(vm, style, f"Toast report: {name}"), encoding="utf-8")


def run(argv, debug=False):
    program_args = []
    if "--" in argv:
        at = argv.index("--")
        argv, program_args = argv[:at], argv[at + 1:]
    parser = build_parser()
    options = parser.parse_args(argv)
    if options.max_steps < 0:
        parser.error("--max-steps cannot be negative")
    for path in options.report:
        if Path(path).suffix.lower() not in (".md", ".html", ".json", ".sarif"):
            parser.error("--report files must end in .md, .html, .json or .sarif")

    def session():
        policy = Policy(not options.no_network, options.allow_read, options.allow_write, options.allow_env)
        return Interpreter(max_steps=options.max_steps, trace=options.trace, policy=policy, args=program_args)

    if not options.file:
        return repl(session)
    source = read(options.file)
    vm, code = session(), 0
    try:
        if debug:
            from .debugger import debug as start
            start(source, options.file, vm)
        else:
            vm.run_source(source, options.file)
    except ToastedError as error:
        show_error(error, source, options.file, options.plain)
        code = 1
    except ExitProgram as leaving:
        code = leaving.code
    except KeyboardInterrupt:
        print("\nStopped.", file=sys.stderr)
        code = 130
    # A partial run still has findings worth keeping.
    save_reports(vm, options.report, Path(options.file).name)
    return code


def check_files(paths):
    from .checker import check
    bad = 0
    for path in paths:
        source = read(path)
        for error in check(source, path):
            print(f"{path}:{error.line}:{error.column}: {error.message}" + (f" {error.hint}" if error.hint else ""))
            bad += 1
    print(f"{bad} problem{'s' * (bad != 1)} found." if bad else f"{len(paths)} file{'s' * (len(paths) != 1)} checked, no problems.")
    return 1 if bad else 0


def format_files(paths):
    from .formatter import format_source, signature
    only_check = "--check" in paths
    paths, changed = [p for p in paths if p != "--check"], 0
    for path in paths:
        source = read(path)
        try:
            result = format_source(source)
            if signature(result) != signature(source):
                return fail(f"{path}: formatting would change the program, so nothing was written")
        except ToastedError as error:
            return fail(f"{path}: {error}")
        if result != source:
            changed += 1
            print(f"{'Would change' if only_check else 'Formatted'} {path}")
            if not only_check:
                Path(path).write_text(result, encoding="utf-8")
    return 1 if only_check and changed else 0


def run_tests(argv):
    p = argparse.ArgumentParser(prog="toast test")
    p.add_argument("paths", nargs="*", default=["."])
    p.add_argument("--network", action="store_true", help="allow live calls inside scopes")
    p.add_argument("--allow-read", action="append", default=[])
    p.add_argument("--allow-write", action="append", default=[])
    options = p.parse_args(argv)
    files = []
    for path in map(Path, options.paths):
        files += sorted({*path.rglob("*_test.toast"), *path.rglob("test_*.toast")}) if path.is_dir() else [path]
    passed = failed = 0
    for file in files:
        source, said = read(file), []
        vm = Interpreter(output=said.append, policy=Policy(options.network, options.allow_read, options.allow_write))
        try:
            vm.run_source(source, str(file))
        except ToastedError as error:
            failed += 1
            show_error(error, source, str(file))
            continue
        for name, fn in vm.tests:
            said.clear()
            vm.steps = 0
            try:
                vm.call(fn)
                passed += 1
                print(f"  ok    {name}")
            except ToastedError as error:
                failed += 1
                print(f"  BURNT {name}")
                for text in said:
                    print(f"        {text}")
                show_error(error, source, str(file))
    print(f"{passed} golden, {failed} burnt" + ("" if passed + failed else ". No test blocks found") + ".")
    return 1 if failed else 0


def assessments(sub):
    from .security_core.reporting import render
    from .security_core.store import AssessmentStore
    store = AssessmentStore()
    try:
        if not sub or sub[0] == "list":
            for item in store.list():
                print(f"{item['id']}  {item['status']:12} {item['name']}")
            return 0
        if sub[0] == "show" and len(sub) > 1:
            print(json.dumps(store.get(sub[1]), indent=2, ensure_ascii=False))
            return 0
        if sub[0] == "status" and len(sub) == 3:
            store.set_status(sub[1], sub[2])
            print(f"Assessment {sub[1]} status: {sub[2]}")
            return 0
        if sub[0] == "finding-status" and len(sub) == 4:
            store.set_finding_status(sub[1], sub[2], sub[3])
            print(f"Finding {sub[2]} status: {sub[3]}")
            return 0
        if sub[0] == "export" and len(sub) > 1:
            print(render(store.get(sub[1]), sub[2] if len(sub) > 2 else "json"))
            return 0
    except (KeyError, ValueError) as error:
        return fail(error.args[0] if error.args else error)
    print("Usage: toast assessments [list|show ID|status ID STATUS|finding-status ID FINDING_ID STATUS|export ID [json|md|html|csv]]", file=sys.stderr)
    return 2


def doctor():
    from .security_core.adapters import AdapterRegistry
    print("Toast external-tool diagnostics")
    for info in AdapterRegistry().inspect():
        print(f"{info.name:12} {'available' if info.installed else 'not installed':14} {info.version or info.executable}")
        if info.capabilities:
            print("  capabilities: " + ", ".join(info.capabilities))
    return 0


def verify_ledger(path):
    from .ledger import verify
    try:
        entries = json.loads(read(path))["ledger"]
    except (ValueError, KeyError, TypeError):
        return fail(f"{path} is not a Toast JSON report")
    bad = verify(entries)
    if bad:
        return fail(f"the ledger was altered at or before {bad}")
    print(f"{len(entries)} entries, chain intact. Final hash: {entries[-1]['hash'] if entries else 'none'}")
    return 0


def disassemble_file(path):
    from .compiler import Compiler, disassemble
    from .lexer import Lexer
    from .parser import Parser
    source = read(path)
    try:
        print("\n".join(disassemble(Compiler(path).compile(Parser(Lexer(source).scan()).parse()))))
    except ToastedError as error:
        show_error(error, source, path)
        return 1
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    command, rest = (argv[0], argv[1:]) if argv else ("", [])
    try:
        if command == "assessments":
            return assessments(rest)
        if command == "doctor":
            return doctor()
        if command == "fortune":
            print(jokes.fortune())
            return 0
        if command == "challenge":
            from .challenges import main as challenge
            return challenge(rest)
        if command == "test":
            return run_tests(rest)
        if command in ("check", "fmt", "dis", "ledger", "debug") and not rest:
            print(f"Usage: toast {command} FILE", file=sys.stderr)
            return 2
        if command == "check":
            return check_files(rest)
        if command == "fmt":
            return format_files(rest)
        if command == "dis":
            return disassemble_file(rest[0])
        if command == "ledger":
            return verify_ledger(rest[0])
        if command == "debug":
            return run(rest, debug=True)
        return run(rest if command == "run" else argv)
    except BrokenPipeError:              # e.g. toast program.toast | head
        import os
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return 0
    except OSError as error:
        return fail(f"{error.filename or ''}: {error.strerror or error}".lstrip(": "))


if __name__ == "__main__":
    raise SystemExit(main())
