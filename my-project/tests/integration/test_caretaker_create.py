from concurrent.futures import ThreadPoolExecutor

import pytest

from shiftsaver_voice_api.errors import APIError
from shiftsaver_voice_api.schemas.caretaker import CaretakerWrite
from shiftsaver_voice_api.services.caretakers import create_caretaker


def test_create_persists_employee_and_audit_event(
    client, database, caretaker_payload
):
    response = client.post(
        "/caretaker",
        headers={"X-API-Key": "test-administrator-key"},
        json=caretaker_payload,
    )

    assert response.status_code == 201
    staff_id = response.json()["caretaker"]["staff_id"]
    with database.transaction() as connection:
        employee = connection.execute(
            "SELECT * FROM employees WHERE staff_id = ?", (staff_id,)
        ).fetchone()
        audit = connection.execute(
            "SELECT * FROM audit_events WHERE staff_id = ?", (staff_id,)
        ).fetchone()

    assert employee["staff_mobile_number"] == "+12025550101"
    assert employee["employee_code"] == "DEMO-001"
    assert audit["actor_role"] == "administrator"
    assert audit["action"] == "create"
    assert "+12025550101" not in str(dict(audit))
    assert "test-administrator-key" not in str(dict(audit))


def test_duplicate_normalized_mobile_number_returns_conflict(
    client, caretaker_payload
):
    headers = {"X-API-Key": "test-administrator-key"}
    first = client.post("/caretaker", headers=headers, json=caretaker_payload)
    second = client.post(
        "/caretaker",
        headers=headers,
        json={
            **caretaker_payload,
            "employee_code": "DEMO-002",
            "staff_mobile_number": "202-555-0101",
        },
    )

    assert first.status_code == 201
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "duplicate_mobile_number"


def test_duplicate_employee_code_leaves_no_partial_record_or_audit(
    client, database, caretaker_payload
):
    headers = {"X-API-Key": "test-administrator-key"}
    first = client.post("/caretaker", headers=headers, json=caretaker_payload)
    second = client.post(
        "/caretaker",
        headers=headers,
        json={
            **caretaker_payload,
            "staff_mobile_number": "+12025550102",
        },
    )

    assert first.status_code == 201
    assert second.status_code == 409
    with database.transaction() as connection:
        employee_count = connection.execute(
            "SELECT COUNT(*) AS count FROM employees"
        ).fetchone()["count"]
        audit_count = connection.execute(
            "SELECT COUNT(*) AS count FROM audit_events"
        ).fetchone()["count"]

    assert employee_count == 1
    assert audit_count == 1


def test_database_write_failure_returns_error_without_partial_records(
    client, database, caretaker_payload
):
    with database.transaction() as connection:
        connection.execute(
            """
            CREATE TRIGGER reject_employee_insert
            BEFORE INSERT ON employees
            BEGIN
                SELECT RAISE(ABORT, 'simulated database write failure');
            END
            """
        )

    response = client.post(
        "/caretaker",
        headers={"X-API-Key": "test-administrator-key"},
        json=caretaker_payload,
    )

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "database_unavailable"
    with database.transaction() as connection:
        employee_count = connection.execute(
            "SELECT COUNT(*) AS count FROM employees"
        ).fetchone()["count"]
        audit_count = connection.execute(
            "SELECT COUNT(*) AS count FROM audit_events"
        ).fetchone()["count"]

    assert employee_count == 0
    assert audit_count == 0


def test_concurrent_equivalent_numbers_create_at_most_one_employee(
    database, caretaker_payload
):
    values = [
        CaretakerWrite.model_validate(
            {**caretaker_payload, "employee_code": "DEMO-001"}
        ),
        CaretakerWrite.model_validate(
            {
                **caretaker_payload,
                "employee_code": "DEMO-002",
                "staff_mobile_number": "202-555-0101",
            }
        ),
    ]

    def create(payload):
        try:
            create_caretaker(database, payload, actor_role="administrator")
            return "created"
        except APIError as error:
            return error.status_code

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(create, values))

    assert sorted(map(str, results)) == ["409", "created"]
    with database.transaction() as connection:
        count = connection.execute(
            "SELECT COUNT(*) AS count FROM employees"
        ).fetchone()["count"]

    assert count == 1
