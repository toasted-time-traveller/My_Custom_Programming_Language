import json
from toasted_traveller.lexer import Lexer
from toasted_traveller.parser import Parser
from toasted_traveller.interpreter import Interpreter
from toasted_traveller.errors import RuntimeErrorTT

def execute(source, tmp_path):
    import os
    os.environ['TOAST_HOME']=str(tmp_path)
    output=[]; vm=Interpreter(output=output.append)
    vm.run(Parser(Lexer(source).scan()).parse())
    return output,vm

def test_native_target_scope_assessment_declarations(tmp_path):
    output,vm=execute('''
target "lab" { address: "192.0.2.10" description: "fixture" }
scope "lab-scope" { allow: ["192.0.2.0/24"] deny: ["192.0.2.200"] authorised: false }
assessment "baseline" { target: "lab" scope: "lab-scope" notes: "planned only" }
print(last_assessment["name"])
print(security.assessment_list()[0]["status"])
''',tmp_path)
    assert output[-2:]==['baseline','planned']
    assert len(vm.globals.values['assessment_baseline']['id'])==36

def test_native_assessment_rejects_target_outside_scope(tmp_path):
    import pytest
    with pytest.raises(RuntimeErrorTT,match='outside'):
        execute('''target "lab" { address: "198.51.100.5" }
scope "s" { allow: ["192.0.2.0/24"] }
assessment "bad" { target: "lab" scope: "s" }''',tmp_path)

def test_scope_deny_list_is_honoured_by_existing_api(tmp_path):
    output,vm=execute('''let s = security.scope("s", ["192.0.2.0/24"], false, "", ["192.0.2.10"])
print(security.in_scope("192.0.2.10", s))''',tmp_path)
    assert output==['false'] and vm.steps>0


def test_native_assessment_can_store_findings_and_evidence(tmp_path):
    output,_=execute('''
target "lab" { address: "192.0.2.10" }
scope "s" { allow: ["192.0.2.0/24"] }
assessment "a" { target: "lab" scope: "s" }
let f = security.finding("Review note", "info", "manual", "Example only")
security.assessment_add_finding("a", f)
let e = security.evidence("note", "sample")
security.assessment_add_evidence("a", e)
print(len(security.assessment_get("a")["findings"]))
print(len(security.assessment_get("a")["evidence"]))
''',tmp_path)
    assert output[-2:]==['1','1']
