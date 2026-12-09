from toasted_traveller.cli import main

def test_cli_version(capsys):
    import pytest
    with pytest.raises(SystemExit) as exc: main(['--version'])
    assert exc.value.code==0
    assert '0.4.0' in capsys.readouterr().out

def test_cli_assessment_commands(tmp_path,monkeypatch,capsys):
    monkeypatch.setenv('TOAST_HOME',str(tmp_path))
    from toasted_traveller.security_core.models import Assessment,Target,Scope
    from toasted_traveller.security_core.store import AssessmentStore
    store=AssessmentStore(); item=Assessment('cli-demo',Target('t','192.0.2.4').to_dict(),Scope('s',('192.0.2.0/24',)).to_dict()); store.create(item)
    assert main(['assessments','list'])==0
    assert 'cli-demo' in capsys.readouterr().out
    assert main(['assessments','show','cli-demo'])==0
    assert '192.0.2.4' in capsys.readouterr().out
    assert main(['assessments','export','cli-demo','md'])==0
    assert '# cli-demo' in capsys.readouterr().out

def test_cli_doctor(capsys):
    assert main(['doctor'])==0
    output=capsys.readouterr().out
    assert 'nmap' in output and 'tshark' in output


def test_cli_status_and_html_export(tmp_path,monkeypatch,capsys):
    monkeypatch.setenv('TOAST_HOME',str(tmp_path))
    from toasted_traveller.security_core.models import Assessment,Target,Scope,Finding
    from toasted_traveller.security_core.store import AssessmentStore
    store=AssessmentStore()
    item=Assessment('cli-status',Target('t','192.0.2.4').to_dict(),Scope('s',('192.0.2.0/24',)).to_dict())
    store.create(item)
    finding=store.add_finding('cli-status',Finding('Review','low','manual','A test finding'))
    assert main(['assessments','status','cli-status','in_progress'])==0
    assert 'in_progress' in capsys.readouterr().out
    assert main(['assessments','finding-status','cli-status',finding['id'],'accepted'])==0
    assert 'accepted' in capsys.readouterr().out
    assert main(['assessments','export','cli-status','html'])==0
    assert '<!doctype html>' in capsys.readouterr().out
