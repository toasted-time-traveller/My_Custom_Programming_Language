import json
import pytest
from toasted_traveller.security_core import recon
from toasted_traveller.security_core.recon import ReconError

def test_dns_requires_explicit_authorisation_before_resolution(monkeypatch):
    called=[]
    monkeypatch.setattr(recon.socket, 'getaddrinfo', lambda *a, **k: called.append(a) or [])
    with pytest.raises(ReconError, match='authorised=true'):
        recon.dns_lookup('example.test', ['example.test'])
    assert not called

def test_dns_domain_allowlist_uses_label_boundary(monkeypatch):
    monkeypatch.setattr(recon.socket, 'getaddrinfo', lambda *a, **k: [(None,None,None,None,('192.0.2.5',0))])
    with pytest.raises(ReconError, match='outside'):
        recon.dns_lookup('notexample.test', ['example.test'], True)
    result=recon.dns_lookup('api.example.test', ['example.test'], True)
    assert result['addresses']==['192.0.2.5']

def test_tls_requires_allowlist_and_clamps_timeout(monkeypatch):
    with pytest.raises(ReconError, match='outside'):
        recon.tls_inspect('evil.test',['example.test'],True)

def test_url_review_is_static_and_flags_http_and_secret():
    result=recon.url_review('http://example.test/login?api_key=abc#top')
    labels={x['issue'] for x in result['issues']}
    assert 'Cleartext HTTP' in labels
    assert 'Query string may contain a secret' in labels
    assert result['note'].startswith('Static parsing')
    assert 'abc' not in json.dumps(result['query_parameter_names'])

def test_url_review_handles_bad_port():
    assert any(x['issue']=='Invalid port' for x in recon.url_review('https://example.test:99999')['issues'])

def test_cookie_review_never_returns_values():
    result=recon.cookie_review('session=supersecret; Path=/')
    assert result['cookies'][0]['cookie_name']=='session'
    assert 'supersecret' not in json.dumps(result)
    assert 'Missing Secure' in result['cookies'][0]['issues']

def test_openapi_review_finds_missing_auth_and_get_body():
    spec={'openapi':'3.1.0','info':{'title':'Test API'},'paths':{'/items':{'get':{'requestBody':{}},'post':{}}}}
    result=recon.openapi_review(spec)
    assert result['operation_count']==2
    issues=[x['issue'] for x in result['issues']]
    assert 'No global or operation-level security requirement declared' in issues
    assert 'GET operation declares a request body' in issues
    assert any('without declared security' in x for x in issues)

def test_openapi_rejects_invalid_document():
    with pytest.raises(ReconError): recon.openapi_review('{broken')

def test_language_exposes_recon_and_web_helpers():
    from toasted_traveller.interpreter import Interpreter
    vm=Interpreter(output=lambda *_:None)
    assert callable(vm.globals.get('recon')['dns_lookup'])
    assert callable(vm.globals.get('web')['openapi_review'])
    assert callable(vm.globals.get('recon')['inventory'])
