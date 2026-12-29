"""Scope enforcement, permissions, sealed values and evidence.

Tests marked `live` open real connections, but only to servers they start on 127.0.0.1.
"""
import http.server
import json
import shutil
import threading

import pytest

from toasted_traveller.errors import RuntimeErrorTT
from toasted_traveller.interpreter import Interpreter
from toasted_traveller.ledger import verify
from toasted_traveller.policy import Policy
from toasted_traveller.security_core.run_report import render
from toasted_traveller.stdlib.security import cvss_score, ioc_extract, jwt_inspect

SCOPE = 'scope "local" { allow: ["127.0.0.0/24"] deny: ["127.0.0.66"] domains: ["localhost"] authorised: true rate: 100 }\n'
CALL = 'recon.ports("127.0.0.1", [1])'


def session(**kw):
    out = []
    return Interpreter(output=out.append, **kw), out


def refused(source, match, **kw):
    vm, _ = session(**kw)
    with pytest.raises(RuntimeErrorTT, match=match) as caught:
        vm.run_source(SCOPE + source)
    return vm, caught.value


@pytest.fixture
def server():
    class Handler(http.server.BaseHTTPRequestHandler):
        seen = []

        def do_GET(self):
            Handler.seen.append((self.path, dict(self.headers)))
            self.send_response(302 if self.path == "/go" else 200)
            self.send_header("Set-Cookie", "a=1; Path=/")
            self.send_header("Set-Cookie", "b=2; Secure")
            if self.path == "/go":
                self.send_header("Location", "http://127.0.1.1/elsewhere")
            self.end_headers()
            self.wfile.write("fresh toast 🍞".encode())

        def log_message(self, *args):
            pass

    made = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=made.serve_forever, daemon=True).start()
    made.seen = Handler.seen
    yield made
    made.shutdown()
    made.server_close()


@pytest.mark.parametrize("source", [
    CALL,
    f'fn make() {{ within scope "local" {{ return () => {CALL} }} }}\nmake()()',
    f'for i in 1..2 {{ within scope "local" {{ break }} }}\n{CALL}',
    f'try {{ within scope "local" {{ burn "x" }} }} catch {{ }}\n{CALL}',
    f'fn g() {{ try {{ yield 1\n burn "x" }} catch {{ yield {CALL} }} }}\nlet it = g()\nwithin scope "local" {{ next(it) }}\nnext(it)',
])
def test_no_live_call_outside_its_block(source):
    vm, error = refused(source, "must run inside a scope")
    assert error.kind == "scope"
    assert vm.ledger.entries[-1]["outcome"].startswith("failed")       # refusals are on the record


@pytest.mark.parametrize("body,match", [
    ('recon.ports("127.0.1.1", [1])', "outside scope"),
    ('recon.ports("127.0.0.66", [1])', "deny list"),
    ('web.fetch("http://example.com/")', "outside scope"),
    ('web.fetch("http://localhost.evil.test/")', "outside scope"),
    ('recon.dns_lookup("example.com")', "outside scope"),
    ('recon.inventory("127.0.0.0/23")', "outside scope|deny"),
    ('scope "tiny" { allow: ["127.0.0.5/32"] authorised: true }\nwithin scope "tiny" { ' + CALL + " }", "outside scope 'tiny'"),
])
def test_scope_limits(body, match):
    refused('within scope "local" { ' + body + " }", match)


def test_nested_scope_cannot_widen():
    refused('scope "tiny" { allow: ["127.0.0.5/32"] authorised: true }\nwithin scope "tiny" { within scope "local" { ' + CALL + " } }", "outside scope 'tiny'")


def test_scope_must_be_authorised_and_in_date():
    refused('scope "no" { allow: ["127.0.0.1"] }\nwithin scope "no" { }', "not authorised")
    refused('scope "old" { allow: ["127.0.0.1"] authorised: true expires: "2020-01-01" }\nwithin scope "old" { }', "ran out")


def test_editing_the_record_inside_the_block_changes_nothing():
    refused('within scope "local" { scope_local.allowed = ["127.0.1.0/24"]\n recon.ports("127.0.1.1", [1]) }', "outside scope")
    refused('scope_local.allowed = ["10.0.0.0/8"]\nwithin scope "local" { }', "/24")


def test_request_budget_survives_reentry():
    refused('scope "b" { allow: ["127.0.0.1"] authorised: true max_requests: 2 rate: 100 }\nfor i in 1..3 { within scope "b" { ' + CALL + " } }", "allows 2 requests")


def test_yield_is_refused_inside_within():
    from toasted_traveller.errors import ParseError
    with pytest.raises(ParseError, match="within"):
        session()[0].run_source(SCOPE + 'fn g() { within scope "local" { yield 1 } }')


def test_no_network_switch():
    refused('within scope "local" { ' + CALL + " }", "--no-network", policy=Policy(network=False))


@pytest.mark.parametrize("address", ["127.0.0.66", "::ffff:127.0.0.66"])
def test_denied_dns_answer_blocks_the_name(monkeypatch, address):
    from toasted_traveller import policy
    monkeypatch.setattr(policy.socket, "getaddrinfo", lambda *a, **k: [(2, 1, 6, "", ("192.0.2.9", 80)), (2, 1, 6, "", (address, 80))])
    refused('within scope "local" { web.fetch("http://localhost/") }', f"resolves to {address}")


def test_live_fetch(server):
    port = server.server_address[1]
    vm, out = session()
    vm.run_source(SCOPE + f'''within scope "local" {{
    let page = web.fetch("http://localhost:{port}/a?b=1", headers: {{Authorization: seal("Bearer hunter2")}})
    print(page.status, page.body, page.cookies.len(), page.address)
    let moved = web.fetch("http://127.0.0.1:{port}/go")
    print(moved.status, moved.location)
    print(recon.ports("127.0.0.1", [{port}]).ports[0].state)
}}''')
    assert out[1:] == ["200 fresh toast 🍞 2 127.0.0.1", "302 http://127.0.1.1/elsewhere", "open"]
    path, headers = server.seen[-3 if len(server.seen) > 2 else 0]
    assert headers["Authorization"] == "Bearer hunter2" and headers["Host"] == f"localhost:{port}"
    assert "hunter2" not in json.dumps(vm.ledger.entries)              # the server got it; the ledger did not


@pytest.mark.skipif(not shutil.which("nmap"), reason="nmap is not installed")
def test_live_nmap_inventory():
    vm, out = session()
    vm.run_source(SCOPE + 'within scope "local" { print(recon.inventory("127.0.0.1").host_count) }')
    assert out[-1] == "1" and vm.ledger.entries[0]["scope"] == "local"


def test_file_permissions(tmp_path):
    (tmp_path / "in").mkdir()
    (tmp_path / "in/log.txt").write_text("one\ntwo")
    (tmp_path / "secret.txt").write_text("no")
    (tmp_path / "in/link").symlink_to(tmp_path / "secret.txt")
    vm, _ = session(policy=Policy(read=[tmp_path / "in"]))
    assert vm.run_source(f'fs.lines("{tmp_path}/in/log.txt")', echo=True) == ["one", "two"]
    for path in ("secret.txt", "in/../secret.txt", "in/link"):
        with pytest.raises(RuntimeErrorTT, match="No permission to read"):
            vm.run_source(f'fs.read("{tmp_path}/{path}")')
    with pytest.raises(RuntimeErrorTT, match="No permission to write"):
        vm.run_source(f'fs.write("{tmp_path}/in/x", "y")')


def test_environment_is_sealed(monkeypatch):
    monkeypatch.setenv("TOKEN", "hunter2")
    vm, out = session(policy=Policy(env=["TOKEN"]))
    vm.run_source('print(env("TOKEN"), env("TOKEN").reveal())')
    assert out == ["<sealed> hunter2"]
    with pytest.raises(RuntimeErrorTT, match="No permission"):
        vm.run_source('env("HOME")')


@pytest.mark.parametrize("source", ['f"{s}"', "str(s)", "json.text({a: [s]})", "pretty([s])", "str({s: s})", "join([s])"])
def test_sealed_values_stay_sealed(source):
    vm, _ = session()
    assert "hunter2" not in vm.run_source('let s = seal("hunter2")\n' + source, echo=True)


def test_findings_cite_their_evidence():
    vm, out = session()
    vm.run_source('''let issues = web.headers({server: "x"})
let serious = issues |> filter(i => i.severity == "high") |> map(i => i.title.upper())
finding "HSTS" { severity: "high" evidence: serious description: "d" }
finding "Hunch" { cvss: "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H" }''')
    first, second = vm.findings
    assert [s["id"] for s in first["sources"]] == ["E1"] and first["sources"][0]["tool"] == "web.headers"
    assert second["sources"] == [] and second["severity"] == "critical"
    assert out[0].endswith("(cites E1)")


def test_ledger_detects_edits():
    vm, _ = session()
    vm.run_source('web.headers({})\nweb.headers({a: "b"})\nioc.extract("10.0.0.1")')
    entries = json.loads(json.dumps(vm.ledger.entries))
    assert verify(entries) is None
    for change in (lambda e: e[1].update(tool="x"), lambda e: e.pop(1), lambda e: e.reverse()):
        copy = json.loads(json.dumps(entries))
        change(copy)
        assert verify(copy) is not None


def test_reports_escape_hostile_text():
    vm, _ = session()
    vm.run_source('finding "<img src=x onerror=1>" { severity: "low" description: "# owned\\n| a | b |" }')
    page = render(vm, "html")
    assert "<img" not in page and "&lt;img" in page
    assert "\n# owned" not in render(vm, "md") and "\\<img" in render(vm, "md")
    sarif = json.loads(render(vm, "sarif"))
    assert sarif["version"] == "2.1.0" and sarif["runs"][0]["results"][0]["level"] == "note"


def test_declarations_do_not_hide_builtins():
    vm, out = session()
    vm.run_source('target "print" { address: "192.0.2.1" }\nprint(target_print.address)')
    assert out[-1] == "192.0.2.1"


@pytest.mark.parametrize("vector,score", [          # published scores from the CVSS 3.1 examples
    ("CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H", 9.8), ("CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:H", 10.0),
    ("CVSS:3.1/AV:N/AC:L/PR:N/UI:R/S:C/C:L/I:L/A:N", 6.1), ("CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N", 7.5),
    ("CVSS:3.1/AV:L/AC:L/PR:L/UI:N/S:U/C:H/I:H/A:H", 7.8), ("CVSS:3.0/AV:N/AC:H/PR:N/UI:R/S:U/C:L/I:N/A:N", 3.1),
    ("CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:N/A:N", 0.0)])
def test_cvss(vector, score):
    assert cvss_score(vector)["score"] == score


def test_jwt_and_ioc():
    issues = [i["issue"] for i in jwt_inspect("eyJhbGciOiJub25lIn0.eyJwYXNzd29yZCI6IngifQ.")["issues"]]
    assert any("alg: none" in i for i in issues) and any("signature is empty" in i for i in issues) and any("password" in i for i in issues)
    found = ioc_extract("hxxps://evil[.]example/a 10.0.0.5 999.1.1.1 fe80::1 v1.2.3.4.5 readme.txt CVE-2024-3094")
    assert found["ips"] == ["10.0.0.5", "fe80::1"] and found["domains"] == ["evil.example"] and found["urls"] == ["https://evil.example/a"]
