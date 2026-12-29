"""The command line: check, fmt, test, debug, dis, reports and challenges."""
import json
from pathlib import Path

import pytest

from toasted_traveller import challenges
from toasted_traveller.checker import check
from toasted_traveller.cli import main
from toasted_traveller.debugger import debug
from toasted_traveller.formatter import format_source, signature
from toasted_traveller.interpreter import Interpreter

ROOT = Path(__file__).parent.parent
EXAMPLES = sorted((ROOT / "examples").glob("*.toast"))
SOLUTIONS = sorted((ROOT / "tests" / "solutions").glob("*.toast"))


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("TOAST_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("TOAST_PLAIN", "0")
    monkeypatch.chdir(tmp_path)
    return tmp_path


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.stem)
def test_examples_check_and_run(path, capsys):
    assert check(path.read_text(), str(path)) == []
    assert main([str(path), "--no-network", f"--allow-read={path.parent}"]) == 0
    assert format_source(path.read_text()) == path.read_text()


def test_check_finds_problems_without_running(home, capsys):
    (home / "x.toast").write_text('print("ran")\nfn later() { retrun_it() }\ncrypto.sha265("x")\n')
    assert main(["check", "x.toast"]) == 1
    out = capsys.readouterr().out
    assert "x.toast:2:14: Unknown name 'retrun_it'" in out and "sha256" in out and "ran" not in out


def test_formatter_is_safe_and_idempotent():
    source = 'fn f() {\nlet s = """a\n   keep\n"""\nreturn [\n1,\n2\n]\n}\n\n\n\nlet n = [1]\n|> len\n'
    once = format_source(source)
    assert once == 'fn f() {\n    let s = """a\n   keep\n"""\n    return [\n        1,\n        2\n    ]\n}\n\nlet n = [1]\n    |> len\n'
    assert format_source(once) == once and signature(once) == signature(source)


def test_test_runner(home, capsys):
    (home / "a_test.toast").write_text('test "good" { assert_equal(1 + 1, 2) }\ntest "bad" { print("clue")\n assert(false, "nope") }')
    assert main(["test"]) == 1
    captured = capsys.readouterr()
    assert "ok    good" in captured.out and "BURNT bad" in captured.out and "clue" in captured.out and "1 golden, 1 burnt" in captured.out
    assert "nope" in captured.err


def test_debugger():
    source = "fn f(a) {\n    let b = a * 2\n    return b\n}\nlet x = f(4)\nprint(x)\n"
    commands, out = iter(["b 3", "c", "p a + b", "v", "w", "o", "p nope", "c"]), []
    vm = Interpreter(output=out.append)
    debug(source, "p.toast", vm, lambda prompt: next(commands), out.append)
    text = "\n".join(out)
    assert "\n12\n" in text and "  b = 8" in text and "f, p.toast:3" in text and "Unknown name 'nope'" in text and out[-1] == "8"


def test_errors_show_the_line(home, capsys):
    (home / "e.toast").write_text("let a = 1\nprnt(a)\n")
    assert main(["e.toast"]) == 1
    text = capsys.readouterr().err
    assert "Burnt at e.toast:2:1" in text and "2 | prnt(a)" in text and "Did you mean 'print'?" in text
    assert main(["e.toast", "--plain"]) == 1
    assert capsys.readouterr().err == "e.toast: Unknown name 'prnt' at 2:1 (Did you mean 'print'?)\n"


def test_reports_and_ledger_command(home, capsys):
    (home / "r.toast").write_text('let h = web.headers({})\nfinding "F" { severity: "high" evidence: h }\n')
    assert main(["r.toast", "--report", "r.json", "--report", "r.html", "--report", "r.md", "--report", "r.sarif"]) == 0
    assert main(["ledger", "r.json"]) == 0
    data = json.loads((home / "r.json").read_text())
    data["ledger"][0]["tool"] = "forged"
    (home / "r.json").write_text(json.dumps(data))
    assert main(["ledger", "r.json"]) == 1


def test_exit_code_and_arguments(home, capsys):
    (home / "x.toast").write_text("print(args())\nexit(3)")
    assert main(["x.toast", "--", "a", "--b"]) == 3
    assert capsys.readouterr().out == '["a", "--b"]\n'


def test_every_challenge_has_a_working_solution():
    assert {p.stem for p in SOLUTIONS} == set(challenges.CHALLENGES)
    for path in SOLUTIONS:
        passed, message = challenges.check(path.stem, path.read_text(), str(path))
        assert passed, message


def test_wrong_solutions_fail():
    for name in challenges.CHALLENGES:
        assert not challenges.check(name, "fn solve(...args) { return 0 }", "x.toast")[0]
    assert not challenges.check("neighbours", "fn solve(c, i) { return net.contains(c, i) }", "x.toast")[0]


def test_dis(home, capsys):
    (home / "d.toast").write_text("fn f(a) { return a + 1 }")
    assert main(["dis", "d.toast"]) == 0
    assert "LOAD_LOCAL" in capsys.readouterr().out
