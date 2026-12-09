import json
import pytest
from toasted_traveller.security_core import Target, Scope, Finding, Evidence, AssessmentStore, validate_target, is_address_in_scope
from toasted_traveller.security_core.models import SecurityModelError
from toasted_traveller.security_core.adapters import Adapter, AdapterRegistry

def test_scope_allow_and_deny_policy():
    target=Target('lab','192.0.2.10')
    scope=Scope('lab-scope',('192.0.2.0/24',),('192.0.2.200',),True)
    assert validate_target(target,scope)=='192.0.2.10'
    assert is_address_in_scope('192.0.2.10',scope)
    assert not is_address_in_scope('192.0.2.200',scope)

def test_scope_requires_authorisation_for_live_activity():
    with pytest.raises(SecurityModelError,match='authorised=true'):
        validate_target(Target('lab','192.0.2.10'),Scope('scope',('192.0.2.0/24',)))

def test_scope_rejects_deny_overlap():
    with pytest.raises(SecurityModelError,match='denied'):
        validate_target(Target('lab','192.0.2.0/24'),Scope('scope',('192.0.2.0/24',),('192.0.2.10',),True))

def test_scope_rejects_broad_ranges():
    with pytest.raises(SecurityModelError,match='broader'):
        Scope('too broad',('192.0.0.0/16',))

def test_assessment_store_round_trip_and_relationships(tmp_path):
    store=AssessmentStore(tmp_path/'assessment.sqlite3')
    target=Target('lab','192.0.2.10').to_dict(); scope=Scope('scope',('192.0.2.0/24',)).to_dict()
    from toasted_traveller.security_core.models import Assessment
    assessment=Assessment('baseline',target,scope,'test')
    created=store.create(assessment)
    finding=Finding('Missing header','low','web','Header absent',confidence='firm')
    store.add_finding(created['id'],finding)
    evidence=Evidence('fixture','sample response')
    store.add_evidence(created['id'],evidence)
    loaded=store.get('baseline')
    assert loaded['name']=='baseline'
    assert loaded['findings'][0]['confidence']=='firm'
    assert loaded['evidence'][0]['sha256']==evidence.sha256
    assert store.list()[0]['id']==created['id']
    assert store.set_status(created['id'],'in_progress')['status']=='in_progress'

def test_store_uses_parameterised_search_strings(tmp_path):
    store=AssessmentStore(tmp_path/'safe.sqlite3')
    from toasted_traveller.security_core.models import Assessment
    record=Assessment("name'; DROP TABLE assessments;--",Target('t','192.0.2.1').to_dict(),Scope('s',('192.0.2.0/24',)).to_dict())
    store.create(record)
    assert store.get(record.name)['name']==record.name

def test_adapter_registry_rejects_arbitrary_objects_and_duplicate_names():
    registry=AdapterRegistry(include_builtins=False)
    class Demo(Adapter): name='demo'; executable='not-a-real-tool'
    registry.register(Demo())
    with pytest.raises(ValueError,match='already registered'): registry.register(Demo())
    with pytest.raises(TypeError): registry.register(object())


def test_assessment_model_rejects_out_of_scope_target():
    import pytest
    from toasted_traveller.security_core.models import Assessment, Target, Scope, SecurityModelError
    with pytest.raises(SecurityModelError, match='outside'):
        Assessment('bad', Target('outside', '198.51.100.7').to_dict(), Scope('s', ('192.0.2.0/24',)).to_dict())


def test_assessment_model_rejects_deny_overlap():
    import pytest
    from toasted_traveller.security_core.models import Assessment, Target, Scope, SecurityModelError
    scope = Scope('s', ('192.0.2.0/24',), ('192.0.2.8/32',))
    with pytest.raises(SecurityModelError, match='denied'):
        Assessment('bad', Target('blocked', '192.0.2.8').to_dict(), scope.to_dict())


def test_finding_status_updates_persist(tmp_path):
    from toasted_traveller.security_core.models import Assessment, Target, Scope, Finding
    from toasted_traveller.security_core.store import AssessmentStore
    store = AssessmentStore(tmp_path / 'db.sqlite3')
    assessment = Assessment('status-test', Target('t', '192.0.2.10').to_dict(), Scope('s', ('192.0.2.0/24',)).to_dict())
    store.create(assessment)
    item = store.add_finding('status-test', Finding('Header review', 'low', 'web', 'Missing header'))
    updated = store.set_finding_status('status-test', item['id'], 'remediated')
    assert updated['status'] == 'remediated'
    assert store.get('status-test')['findings'][0]['status'] == 'remediated'


def test_report_exports_escape_untrusted_html(tmp_path):
    from toasted_traveller.security_core.reporting import render
    record = {'name': '<script>alert(1)</script>', 'target': {'name': 'lab', 'address': '192.0.2.1'},
              'findings': [{'severity': 'high', 'title': '<img src=x>', 'description': 'x', 'remediation': 'fix'}],
              'evidence': [], 'notes': '<b>not markup</b>'}
    output = render(record, 'html')
    assert '<script>' not in output and '&lt;script&gt;' in output
    assert '<img src=x>' not in output and '&lt;img' in output
    assert '&lt;b&gt;not markup&lt;/b&gt;' in output
    assert render(record, 'csv').startswith('id,severity,title,category')
    assert '"severity"' in render(record, 'json')


def test_finding_status_rejects_unknown_state(tmp_path):
    import pytest
    from toasted_traveller.security_core.store import AssessmentStore
    with pytest.raises(ValueError, match='Finding status'):
        AssessmentStore(tmp_path / 'db.sqlite3').set_finding_status('missing', 'x', 'owned')
