"""Each test here failed before the core language fixes."""
import pytest
from toasted_traveller.cli import execute, open_brackets
from toasted_traveller.errors import LexError, ParseError, RuntimeErrorTT
from toasted_traveller.interpreter import Interpreter
from toasted_traveller.security import SecurityError, require_scope, scope, target, web_review


def run(src, **kw):
    out = []
    execute(src, Interpreter(output=out.append, **kw))
    return out


def test_assign_from_index_expression():
    assert run('let xs = [1, 2]\nlet t = 0\nt = xs[0]\nxs[0] = xs[1]\nxs[1] = t\nprint(xs)\nprint(t)') == ['[2, 1]', '1']


@pytest.mark.parametrize('x,expected', [(1, 'a'), (2, 'b'), (3, 'c'), (4, 'd')])
def test_else_if_chain(x, expected):
    assert run(f'let x = {x}\nif x == 1 {{ print("a") }}\nelse if x == 2 {{ print("b") }}\nelse if x == 3 {{ print("c") }}\nelse {{ print("d") }}') == [expected]


def test_multiline_literals_calls_and_trailing_commas():
    assert run('let m = {\n  "a": [\n    1,\n    2,\n  ],\n}\nprint(\n  m["a"],\n  (1\n   + 2)\n)\nprint("after")') == ['[1, 2] 3', 'after']


@pytest.mark.parametrize('src,where', [('let a = 1\n\nprint(a + nope)', '3:11'), ('let a = 1\nprint(a / 0)', '2:9'), ('fn f() {\n  return [1][5]\n}\nf()', '2:13')])
def test_runtime_errors_have_locations(src, where):
    with pytest.raises(RuntimeErrorTT, match=f'at {where}$'):
        run(src)


def test_runaway_recursion_is_a_toast_error():
    with pytest.raises(RuntimeErrorTT, match='too deep'):
        run('fn f() { return f() }\nf()', max_steps=10**7)


def test_break_does_not_escape_function():
    with pytest.raises(ParseError, match='outside a loop'):
        run('fn f() { break }\nwhile true { f() }')


def test_modules_are_read_only():
    with pytest.raises(RuntimeErrorTT, match='read-only'):
        run('crypto["sha256"] = "x"')


def test_unicode_digit_is_a_lex_error():
    with pytest.raises(LexError):
        run('print(²)')


def test_declaration_words_are_usable_as_names():
    assert run('let scope = 1\nscope = 2\nprint(scope)') == ['2']


def test_target_and_scope_may_share_a_name(tmp_path, monkeypatch):
    monkeypatch.setenv('TOAST_HOME', str(tmp_path))
    assert 'Assessment created' in run('target "lab" { address: "192.0.2.1" }\nscope "lab" { allow: ["192.0.2.0/24"] }\nassessment "a" { target: "lab", scope: "lab" }')[-1]


def test_largest_factorial_is_printable():
    assert len(run('print(factorial(5000))')[0]) == 16326


def test_repl_bracket_counting():
    assert open_brackets('let s = "{"  # (') == 0
    assert open_brackets('let xs = [') == 1


def test_edited_scope_cannot_exceed_width_limit():
    s = scope('lab', ['192.0.2.0/24'], True)
    s['allowed'] = ['10.0.0.0/8']
    with pytest.raises(SecurityError, match='/24'):
        require_scope(target('wide', '10.0.0.0/8'), s)


def test_insecure_cookie_is_reported():
    titles = lambda r: [f['title'] for f in web_review('GET /', r)]
    assert titles('Set-Cookie: a=secure; Path=/') == ['Cookie Secure attribute not observed']
    assert titles('Set-Cookie: a=1; Secure; HttpOnly') == []
