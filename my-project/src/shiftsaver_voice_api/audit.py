import sqlite3
from datetime import datetime, timezone
from uuid import uuid4


def append_audit_event(
    connection: sqlite3.Connection,
    *,
    actor_role: str,
    action: str,
    staff_id: str | None,
    outcome: str,
) -> None:
    if actor_role not in {"service", "administrator"}:
        raise ValueError("Invalid audit actor role.")
    if action not in {"create", "read", "update", "deactivate", "authorization_failure"}:
        raise ValueError("Invalid audit action.")
    if outcome not in {"success", "failure"}:
        raise ValueError("Invalid audit outcome.")

    occurred_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    connection.execute(
        """
        INSERT INTO audit_events (audit_id, actor_role, action, staff_id, occurred_at, outcome)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (str(uuid4()), actor_role, action, staff_id, occurred_at, outcome),
    )
