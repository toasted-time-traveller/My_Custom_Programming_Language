"""Language features added in 0.6."""
import pytest

from toasted_traveller.errors import ParseError, RuntimeErrorTT, ToastedError
from toasted_traveller.interpreter import Interpreter


def run(src, **kw):
    out = []
    Interpreter(output=out.append, **kw).run_source(src)
    return out


def value(expression, setup=""):
    return Interpreter(output=lambda text: None).run_source(f"{setup}\n{expression}", echo=True)


@pytest.mark.parametrize("expression,wanted", [
    ("2 ** 10", 1024), ("7 // 2", 3), ("-2 ** 2", -4), ("0xff & 0b1010", 10), ("5 ^ 1 | 8", 12), ("1 << 4 >> 1", 8), ("~5", -6),
    ("1_000 + 1e3", 2000.0), ("1..4", [1, 2, 3, 4]), ("[1, 2] + [3]", [1, 2, 3]), ('"ab" * 3', "ababab"),
    ("2 in [1, 2]", True), ('"x" not in "abc"', True), ('"a" in {a: 1}', True),
    ("null ?? 3", 3), ("0 ?? 3", 0), ("null?.x", None), ("{a: null}.a?.b ?? 7", 7),
    ("1 if false else 2", 2), ("not 1 == 2", True), ("1 == true", False), ("[1, true] == [1, 1]", False), ("1 == 1.0", True),
    ('"hello"[1:3]', "el"), ("[1, 2, 3][-1]", 3), ("[1, 2, 3][:2]", [1, 2]),
    ("[x * x for x in 1..5 if x % 2 == 1]", [1, 9, 25]), ('({[k]: v + 1 for k, v in {a: 1}})', {"a": 2}),
    ("[1, ...[2, 3], 4]", [1, 2, 3, 4]), ("{...{a: 1, b: 2}, b: 3}", {"a": 1, "b": 3}),
    ("3 is number", True), ('"x" is not number', True), ("null is null", True),
    ('f"{1 + 1} {{x}} {3.14159:.2f} {"in" + "ner"}"', "2 {x} 3.14 inner"), (r'r"\d+"', r"\d+"), ('"\\x41\\u{1F35E}"', "A🍞"),
    ("[3, 1, 2] |> sort |> map(x => x * 2) |> sum", 12), ("[3, 1, 2].sort(desc: true).first()", 3),
    ("(x => y => x + y)(1)(2)", 3), ("fn(a, b = 2) { return a * b }(4)", 8),
])
def test_expressions(expression, wanted):
    result = value(expression)
    assert result == wanted and type(result) is type(wanted)


def test_let_unpacking_and_swap():
    assert run('let {host, port: p} = {host: "a", port: 1}\nlet [x, ...rest] = [1, 2, 3]\n[x, p] = [p, x]\nprint(host, x, p, rest)') == ["a 1 1 [2, 3]"]
    with pytest.raises(RuntimeErrorTT, match="Expected 2 items"):
        run("let [a, b] = [1]")


def test_compound_assignment_evaluates_its_target_once():
    assert run("let calls = 0\nfn at() { calls += 1\n return 0 }\nlet xs = [5]\nxs[at()] += 1\nprint(xs, calls)") == ["[6] 1"]


def test_constants():
    with pytest.raises(ParseError, match="constant"):
        run("const A = 1\nA = 2")
    with pytest.raises(ParseError, match="constant"):
        run("fn f() { burnt a = 1\n return () => { a = 2 } }")
    vm = Interpreter(output=lambda t: None)
    vm.run_source("const A = 1")
    with pytest.raises(ToastedError, match="constant"):
        vm.run_source("A = 2")


def test_closures_capture_a_fresh_loop_variable():
    assert run("let fs = []\nfor i in 1..3 { fs.push(() => i) }\nprint([f() for f in fs])") == ["[1, 2, 3]"]


def test_deep_recursion_and_mutual_local_functions():
    assert value("depth(9000)", "fn depth(n) { return 0 if n == 0 else 1 + depth(n - 1) }") == 9000
    assert value("f()", "fn f() { fn even(n) { return true if n == 0 else odd(n - 1) }\n fn odd(n) { return false if n == 0 else even(n - 1) }\n return even(500) }") is True


def test_arguments():
    setup = "fn f(a, b = a * 2, ...rest) { return [a, b, rest] }"
    assert value("f(1)", setup) == [1, 2, []]
    assert value("f(1, 2, 3, 4)", setup) == [1, 2, [3, 4]]
    assert value("f(b: 5, a: 1)", setup) == [1, 5, []]
    assert value("f(...[1, 2, 3])", setup) == [1, 2, [3]]
    with pytest.raises(RuntimeErrorTT, match="no parameter 'c'"):
        value("f(1, c: 2)", setup)
    with pytest.raises(RuntimeErrorTT, match="expects at least 1"):
        value("f()", setup)


MATCH = """fn kind(x) { return match x {
    0 => "zero"
    1..1023 | 65535 => "special"
    n is number if n < 0 => "negative"
    [] => "empty"
    [one] => f"one {one}"
    [head, ...tail] => f"{head} then {tail.len()}"
    Finding {severity: "high" | "critical", title} => f"urgent {title}"
    {port: 22, state} => state
    s is string => { let t = s.upper()
        t + "!" }
    _ => "other"
} }"""


@pytest.mark.parametrize("given,wanted", [
    ("0", "zero"), ("80", "special"), ("65535", "special"), ("-4", "negative"), ("5000", "other"), ("[]", "empty"), ("[7]", "one 7"),
    ("[1, 2, 3]", "1 then 2"), ('{kind: "Finding", severity: "high", title: "T"}', "urgent T"), ('{port: 22, state: "open"}', "open"),
    ('"hi"', "HI!"), ("true", "other"), ("{port: 23}", "other")])
def test_match(given, wanted):
    assert value(f"kind({given})", MATCH) == wanted


def test_match_must_be_exhaustive():
    with pytest.raises(RuntimeErrorTT, match="No match arm accepts 5"):
        value("match 5 { 1 => 2 }")


def test_try_catch_finally():
    out = run("""fn f() { try { return "value" } finally { print("cleanup") } }
print(f())
for i in 1..4 { try { if i == 1 { continue }
    if i == 3 { break }
    print(i) } finally { print("end", i) } }
try { throw {kind: "odd", message: "hm", code: 7} } catch e { print(e.kind, e.message, e.code, e.line) }
try { try { nope } finally { print("inner") } } catch e { print(e.kind) }""")
    assert out == ["cleanup", "value", "end 1", "2", "end 2", "end 3", "odd hm 7 6", "inner", "name"]


def test_budget_cannot_be_caught():
    with pytest.raises(RuntimeErrorTT, match="Execution limit"):
        run("while true { try { while true { } } catch { } }", max_steps=1000)


def test_records():
    out = run("""record Host { ip, ports = []
    fn risky() { return 23 in self.ports }
}
let h = Host("a", ports: [23])
h.ip = "b"
print(h, h.risky(), h is Host, h == Host("b", [23]), Host("x").ports)
print(match h { Host {ip} => ip })""")
    assert out == ['Host(ip: "b", ports: [23]) true true true []', "b"]
    with pytest.raises(RuntimeErrorTT, match="no field 'ipp'"):
        run('record H { ip }\nlet h = H("a")\nh.ipp = 1')


def test_generators():
    setup = "fn count() { let n = 0\n while true { yield n\n n += 1 } }"
    assert value("count().take(3)", setup) == [0, 1, 2]
    assert run(setup + "\nfor n in count() { if n > 2 { break }\n print(n) }") == ["0", "1", "2"]


def test_data_cannot_replace_map_methods():
    assert value('json.parse("{\\"keys\\": 1}").keys()') == ["keys"]


def test_imports(tmp_path):
    (tmp_path / "lib.toast").write_text('let _hidden = 1\nlet n = 41\nfn next_n() { n += 1\n return n }\ntest "not run by importers" { assert(false) }')
    main = tmp_path / "main.toast"
    out = []
    vm = Interpreter(output=out.append)
    vm.run_source('import "lib.toast" as lib\nimport { next_n } from "lib.toast"\nprint(next_n(), lib.next_n())', str(main))
    assert out == ["42 43"] and vm.tests == []
    with pytest.raises(RuntimeErrorTT, match="no member '_hidden'"):
        vm.run_source('import { _hidden } from "lib.toast"', str(main))
    (tmp_path / "a.toast").write_text('import "b.toast"')
    (tmp_path / "b.toast").write_text('import "a.toast"')
    with pytest.raises(RuntimeErrorTT, match="import each other"):
        vm.run_source('import "a.toast"', str(main))


def test_statements_need_separators():
    for source in ("let x = 5 7", "retrun 5", "print(1) print(2)"):
        with pytest.raises(ParseError, match="Expected the statement to end"):
            run(source)


@pytest.mark.parametrize("source,hint", [("prnt(1)", "'print'"), ("crypto.sha265(1)", "'sha256'"), ("[1].psh(2)", "'push'"),
                                         ("print(True)", "'true'"), ('"a" + 1', "f-string"), ("{port: 1}.prt", "'port'")])
def test_errors_suggest_a_fix(source, hint):
    with pytest.raises(RuntimeErrorTT) as caught:
        run(source)
    assert hint in caught.value.hint


def test_nested_output_is_unambiguous():
    assert run('print(["1", 1], {a: "x", "b c": null})') == ['["1", 1] {a: "x", "b c": null}']


def test_huge_results_are_refused():
    for source in ("9 ** 9 ** 9", "1 << 10 ** 9", '"a" * 10 ** 9', "0..10 ** 9"):
        with pytest.raises(RuntimeErrorTT) as caught:
            value(source)
        assert caught.value.kind == "limit"
