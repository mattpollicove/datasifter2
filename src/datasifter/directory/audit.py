"""Local audit logging for executed directory writes."""

from __future__ import annotations

import json
import os
from collections.abc import Mapping
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from threading import Lock
from typing import Any, Literal

from datasifter.config import DirectoryProfile

REDACTED = "<redacted>"
SENSITIVE_ATTRIBUTES = frozenset(
    {
        "userpassword",
        "unicodepwd",
        "authpassword",
        "dbcspwd",
        "supplementalcredentials",
        "sambantpassword",
        "sambalmpassword",
        "krbprincipalkey",
    }
)

AuditOutcome = Literal["attempted", "success", "error"]


def is_sensitive_attribute(attribute: str) -> bool:
    return attribute.split(";", 1)[0].casefold() in SENSITIVE_ATTRIBUTES


def _json_value(value: Any, attribute: str = "") -> Any:
    if attribute and is_sensitive_attribute(attribute):
        return REDACTED
    if isinstance(value, bytes):
        return f"<binary value: {len(value)} bytes>"
    if isinstance(value, (datetime, date, time)):
        return value.isoformat()
    if isinstance(value, timedelta):
        return str(value)
    if isinstance(value, Mapping):
        return {
            str(key): _json_value(item, str(key))
            for key, item in value.items()
        }
    if isinstance(value, (list, tuple, set)):
        return [_json_value(item) for item in value]
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    return f"<unsupported value: {type(value).__name__}>"


def _raw_attributes(entry: Mapping[str, Any] | None) -> dict[str, Any]:
    if entry is None:
        return {}
    return {
        str(name): values
        for name, values in entry.items()
        if str(name).casefold() != "dn"
    }


def _attribute_diff(
    before: Mapping[str, Any] | None,
    after: Mapping[str, Any] | None,
) -> dict[str, dict[str, Any]]:
    old_values = _raw_attributes(before)
    new_values = _raw_attributes(after)
    old_by_name = {name.casefold(): (name, value) for name, value in old_values.items()}
    new_by_name = {name.casefold(): (name, value) for name, value in new_values.items()}
    changes: dict[str, dict[str, Any]] = {}
    for key in sorted(old_by_name.keys() | new_by_name.keys()):
        old = old_by_name.get(key)
        new = new_by_name.get(key)
        if old is not None and new is not None and old[1] == new[1]:
            continue
        if new is not None:
            name = new[0]
        elif old is not None:
            name = old[0]
        else:
            continue
        changes[name] = {
            "before": _json_value(old[1], name) if old is not None else None,
            "after": _json_value(new[1], name) if new is not None else None,
        }
    return changes


class DirectoryWriteAuditLog:
    """Append local JSONL records without persisting credential material."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self._lock = Lock()

    def record_write(
        self,
        *,
        event_id: str,
        profile: DirectoryProfile,
        operation: str,
        target_dn: str,
        outcome: AuditOutcome,
        source_dn: str | None = None,
        before: Mapping[str, Any] | None = None,
        after: Mapping[str, Any] | None = None,
        before_status: str | None = None,
        after_status: str | None = None,
        requested_changes: Mapping[str, Any] | None = None,
        error_type: str | None = None,
    ) -> None:
        event: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event_id": event_id,
            "profile": {"id": profile.profile_id, "name": profile.name},
            "operation": operation,
            "target_dn": target_dn,
            "outcome": outcome,
        }
        if source_dn is not None:
            event["source_dn"] = source_dn
        if before_status is not None:
            event["before_status"] = before_status
        if after_status is not None:
            event["after_status"] = after_status
        if outcome != "attempted" and (
            before is not None or after is not None or requested_changes is not None
        ):
            changes = _attribute_diff(before, after)
            for name in requested_changes or {}:
                if is_sensitive_attribute(str(name)):
                    changes.setdefault(
                        str(name),
                        {"before": REDACTED, "after": REDACTED},
                    )
            event["attribute_diff"] = changes
        if requested_changes is not None:
            event["requested_changes"] = _json_value(requested_changes)
        if error_type is not None:
            event["error_type"] = error_type

        encoded = (json.dumps(event, separators=(",", ":"), ensure_ascii=True) + "\n").encode()
        with self._lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            descriptor = os.open(self.path, os.O_APPEND | os.O_CREAT | os.O_WRONLY, 0o600)
            with os.fdopen(descriptor, "ab") as stream:
                stream.write(encoded)
                stream.flush()
                os.fsync(stream.fileno())
