import json
import sqlite3
import stat

import pytest

from shiftsaver_voice_api.database.connection import Database


def employee_values(staff_id, employee_code, mobile_number=None):
    return (
        staff_id,
        "demo-carecenter-001",
        f"Demo {staff_id}",
        employee_code,
        mobile_number,
        json.dumps(["caregiver"]),
        json.dumps([]),
        json.dumps([]),
        1,
        0,
        None,
        None,
    )


def insert_employee(connection, values):
    connection.execute(
        """
        INSERT INTO employees (
            staff_id, carecenter_id, display_name, employee_code,
            staff_mobile_number, roles, qualifications, certifications,
            active, contact_allowed, weekly_hours_limit, overtime_limit
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        values,
    )


def test_database_initializes_shared_schema_and_carecenter(database):
    with database.transaction() as connection:
        carecenter = connection.execute(
            "SELECT carecenter_id, timezone FROM carecenters"
        ).fetchone()
        tables = {
            row["name"]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }

    assert carecenter["carecenter_id"] == "demo-carecenter-001"
    assert carecenter["timezone"] == "UTC"
    assert {
        "employees",
        "availability",
        "shifts",
        "coverage_cases",
        "call_offs",
        "audit_events",
    } <= tables
    assert stat.S_IMODE(database.path.stat().st_mode) == 0o600


def test_database_rejects_in_memory_storage():
    with pytest.raises(ValueError, match="persistent SQLite database file"):
        Database(":memory:")


def test_employee_foreign_key_and_unique_constraints_are_enforced(database):
    with database.transaction() as connection:
        insert_employee(
            connection,
            employee_values("staff-1", "EMP-1", "+12025550101"),
        )
        with pytest.raises(sqlite3.IntegrityError):
            insert_employee(
                connection,
                employee_values("staff-2", "EMP-1", "+12025550102"),
            )
        with pytest.raises(sqlite3.IntegrityError):
            insert_employee(
                connection,
                employee_values("staff-3", "EMP-3", "+12025550101"),
            )
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                """
                INSERT INTO employees (
                    staff_id, carecenter_id, display_name, employee_code,
                    roles, qualifications, certifications, active, contact_allowed
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "staff-4",
                    "unknown-carecenter",
                    "Demo Staff",
                    "EMP-4",
                    "[]",
                    "[]",
                    "[]",
                    1,
                    0,
                ),
            )


def test_unique_mobile_constraint_allows_multiple_null_numbers(database):
    with database.transaction() as connection:
        insert_employee(connection, employee_values("staff-1", "EMP-1"))
        insert_employee(connection, employee_values("staff-2", "EMP-2"))

        count = connection.execute(
            "SELECT COUNT(*) AS count FROM employees WHERE staff_mobile_number IS NULL"
        ).fetchone()["count"]

    assert count == 2


def test_database_transaction_rolls_back_on_failure(database):
    with pytest.raises(RuntimeError):
        with database.transaction() as connection:
            insert_employee(
                connection,
                employee_values("staff-1", "EMP-1", "+12025550101"),
            )
            raise RuntimeError("simulate a failed write")

    with database.transaction() as connection:
        count = connection.execute("SELECT COUNT(*) AS count FROM employees").fetchone()[
            "count"
        ]

    assert count == 0
