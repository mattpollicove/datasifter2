import json
from contextlib import contextmanager
from types import SimpleNamespace

import pytest

from datasifter.directory.audit import DirectoryWriteAuditLog
from datasifter.directory.service import LDAPOperationError, LDAPService


def _service(directory, path):
    base_service = directory.adapter(transport="ldaps")._service
    return LDAPService(
        base_service.profile,
        base_service.password,
        trust_store=base_service.trust_store,
        audit_log=DirectoryWriteAuditLog(path),
    )


def _events(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_modify_audit_records_diff_and_redacts_passwords(standard, tmp_path):
    dn = "cn=Audit,ou=People,dc=test"
    standard.add(
        dn,
        {
            "objectClass": ["inetOrgPerson"],
            "sn": ["Audit"],
            "uid": ["audit"],
            "description": ["before"],
            "userPassword": ["old-secret"],
        },
    )
    path = tmp_path / "logs" / "writes.jsonl"

    _service(standard, path).modify_entry(
        dn,
        {
            "description": [("replace", ["after"])],
            "userPassword": [("replace", ["new-secret"])],
        },
    )

    events = _events(path)
    assert [event["outcome"] for event in events] == ["attempted", "success"]
    result = events[-1]
    assert result["profile"]["name"] == "mock"
    assert result["target_dn"] == dn
    assert result["operation"] == "password_reset"
    assert result["attribute_diff"]["description"] == {
        "before": ["before"],
        "after": ["after"],
    }
    assert result["attribute_diff"]["userPassword"] == {
        "before": "<redacted>",
        "after": "<redacted>",
    }
    contents = path.read_text(encoding="utf-8")
    assert "old-secret" not in contents
    assert "new-secret" not in contents


def test_create_audit_records_attributes_and_redacts_passwords(standard, tmp_path):
    dn = "cn=Audit Create,ou=People,dc=test"
    path = tmp_path / "writes.jsonl"

    _service(standard, path).add_entry(
        dn,
        {
            "objectClass": ["inetOrgPerson"],
            "sn": ["Create"],
            "uid": ["audit-create"],
            "userPassword": ["create-secret"],
        },
    )

    result = _events(path)[-1]
    assert result["operation"] == "create"
    assert result["outcome"] == "success"
    assert result["attribute_diff"]["userPassword"] == {
        "before": None,
        "after": "<redacted>",
    }
    assert "create-secret" not in path.read_text(encoding="utf-8")


def test_password_reset_method_audits_without_logging_secret_values(
    standard, tmp_path, monkeypatch
):
    dn = "cn=Ada,ou=People,dc=test"
    path = tmp_path / "writes.jsonl"
    service = _service(standard, path)
    snapshots = iter(
        (
            {"dn": dn, "attributes": {"userPassword": ["old-secret"]}},
            {"dn": dn, "attributes": {"userPassword": ["new-secret"]}},
        )
    )
    calls = []

    def modify_password(target_dn, new_password, old_password):
        calls.append((target_dn, new_password, old_password))
        return True

    connection = SimpleNamespace(
        request={},
        extend=SimpleNamespace(standard=SimpleNamespace(modify_password=modify_password)),
    )

    @contextmanager
    def fake_connection(*_args, **_kwargs):
        yield connection

    monkeypatch.setattr(service, "_connection", fake_connection)
    monkeypatch.setattr(service, "search", lambda *_args, **_kwargs: [next(snapshots)])
    service.change_password(dn, "new-secret", "old-secret")

    assert calls == [(dn, "new-secret", "old-secret")]
    events = _events(path)
    assert events[-1]["operation"] == "password_reset"
    assert events[-1]["outcome"] == "success"
    assert events[-1]["attribute_diff"]["userPassword"] == {
        "before": "<redacted>",
        "after": "<redacted>",
    }
    assert "old-secret" not in path.read_text(encoding="utf-8")
    assert "new-secret" not in path.read_text(encoding="utf-8")


def test_move_and_delete_audit_target_dns_and_before_after(standard, tmp_path):
    path = tmp_path / "writes.jsonl"
    service = _service(standard, path)
    source_dn = "cn=Ada,ou=People,dc=test"
    renamed_dn = "cn=Ada Renamed,ou=People,dc=test"
    target_dn = "cn=Ada Renamed,ou=Staff,dc=test"

    service.move_entry(source_dn, "cn=Ada Renamed")
    service.move_entry(
        renamed_dn,
        "cn=Ada Renamed",
        new_superior="ou=Staff,dc=test",
    )
    service.delete_entry(target_dn)

    events = _events(path)
    moves = [event for event in events if event["operation"] == "move"]
    deletes = [event for event in events if event["operation"] == "delete"]
    move = moves[-1]
    delete = deletes[-1]
    assert moves[0]["source_dn"] == source_dn
    assert move["source_dn"] == renamed_dn
    assert move["target_dn"] == target_dn
    assert move["outcome"] == "success"
    assert delete["target_dn"] == target_dn
    assert delete["outcome"] == "success"
    assert delete["attribute_diff"]


def test_failed_write_is_audited_with_error_outcome(standard, tmp_path):
    path = tmp_path / "writes.jsonl"
    service = _service(standard, path)

    with pytest.raises(LDAPOperationError):
        service.modify_entry("cn=Missing,dc=test", {"description": [("replace", ["x"])]})

    result = _events(path)[-1]
    assert result["outcome"] == "error"
    assert result["error_type"] == "LDAPResultError"


def test_recursive_delete_audits_each_removed_entry(standard, tmp_path):
    path = tmp_path / "writes.jsonl"

    _service(standard, path).delete_entry("ou=Team,ou=People,dc=test", recursive=True)

    deleted = [
        event
        for event in _events(path)
        if event["operation"] == "delete" and event["outcome"] == "success"
    ]
    assert {event["target_dn"] for event in deleted} == {
        "cn=Deep,ou=Team,ou=People,dc=test",
        "ou=Team,ou=People,dc=test",
    }


def test_unavailable_audit_log_blocks_write_before_connecting(standard, tmp_path, monkeypatch):
    invalid_parent = tmp_path / "not-a-directory"
    invalid_parent.write_text("x", encoding="utf-8")
    service = _service(standard, invalid_parent / "writes.jsonl")

    def unexpected_connection(*_args, **_kwargs):
        pytest.fail("the write must be blocked before opening LDAP")

    monkeypatch.setattr(service, "_connection", unexpected_connection)
    with pytest.raises(LDAPOperationError, match="blocked"):
        service.modify_entry(
            "cn=Ada,ou=People,dc=test",
            {"description": [("replace", ["not applied"])]},
        )
    assert standard.read("cn=Ada,ou=People,dc=test").get("description", []) == []


def test_final_audit_failure_reports_that_write_was_applied(standard, tmp_path):
    class FailOnSuccess(DirectoryWriteAuditLog):
        def record_write(self, **kwargs):
            if kwargs["outcome"] == "success":
                raise OSError("disk full")
            super().record_write(**kwargs)

    base_service = standard.adapter(transport="ldaps")._service
    service = LDAPService(
        base_service.profile,
        base_service.password,
        trust_store=base_service.trust_store,
        audit_log=FailOnSuccess(tmp_path / "writes.jsonl"),
    )

    with pytest.raises(LDAPOperationError, match="change was applied"):
        service.modify_entry(
            "cn=Ada,ou=People,dc=test",
            {"description": [("replace", ["applied"])]},
        )
    assert standard.read("cn=Ada,ou=People,dc=test")["description"] == [b"applied"]
