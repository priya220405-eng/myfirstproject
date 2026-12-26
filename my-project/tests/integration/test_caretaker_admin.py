from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

from shiftsaver_voice_api.config import Settings
from shiftsaver_voice_api.database.connection import Database
from shiftsaver_voice_api.main import create_app


ADMIN_KEY = "test-administrator-key"


def create_caretaker(client, payload):
    response = client.post(
        "/caretaker",
        headers={"X-API-Key": ADMIN_KEY},
        json=payload,
    )
    assert response.status_code == 201
    return response.json()["caretaker"]["staff_id"]


def test_update_persists_complete_profile_and_audits_atomically(
    client, database, caretaker_payload
):
    staff_id = create_caretaker(client, caretaker_payload)
    update = {
        **caretaker_payload,
        "display_name": "Updated Demo Caretaker",
        "employee_code": "DEMO-UPDATED",
        "staff_mobile_number": "202-555-0103",
        "qualifications": ["approved-demo-qualification"],
        "certifications": ["provisional-demo-cert"],
        "weekly_hours_limit": 32,
    }

    response = client.put(
        f"/caretaker/{staff_id}",
        headers={"X-API-Key": ADMIN_KEY},
        json=update,
    )

    assert response.status_code == 200
    with database.transaction() as connection:
        employee = connection.execute(
            "SELECT * FROM employees WHERE staff_id = ?", (staff_id,)
        ).fetchone()
        audit = connection.execute(
            """
            SELECT action, actor_role, staff_id, outcome
            FROM audit_events
            WHERE action = 'update' AND staff_id = ?
            """,
            (staff_id,),
        ).fetchone()

    assert employee["staff_id"] == staff_id
    assert employee["display_name"] == "Updated Demo Caretaker"
    assert employee["employee_code"] == "DEMO-UPDATED"
    assert employee["staff_mobile_number"] == "+12025550103"
    assert employee["weekly_hours_limit"] == 32
    assert audit["actor_role"] == "administrator"
    assert audit["staff_id"] == staff_id
    assert audit["outcome"] == "success"


def test_delete_preserves_linked_history_and_writes_one_audit_event(
    client, database, caretaker_payload
):
    staff_id = create_caretaker(client, caretaker_payload)
    with database.transaction() as connection:
        connection.execute(
            """
            INSERT INTO shifts (
                shift_id, carecenter_id, staff_id, work_date, role,
                required_qualifications, starts_at, ends_at, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "retained-shift",
                "demo-carecenter-001",
                staff_id,
                "2026-12-26",
                "caregiver",
                "[]",
                "2026-12-26T08:00:00Z",
                "2026-12-26T16:00:00Z",
                "scheduled",
            ),
        )
        connection.execute(
            """
            INSERT INTO coverage_cases (
                case_id, source, source_event_key, staff_id, shift_id, state,
                opened_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "retained-case",
                "phase1_simulation",
                "retained-event",
                staff_id,
                "retained-shift",
                "searching",
                "2026-12-25T00:00:00Z",
                "2026-12-25T00:00:00Z",
            ),
        )
        connection.execute(
            """
            INSERT INTO call_offs (
                call_off_id, case_id, staff_id, shift_id, confirmed_at, idempotency_key
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                "retained-calloff",
                "retained-case",
                staff_id,
                "retained-shift",
                "2026-12-25T00:00:00Z",
                "retained-calloff-key",
            ),
        )
        connection.execute(
            """
            INSERT INTO availability (
                availability_id, staff_id, starts_at, ends_at, available
            ) VALUES (?, ?, ?, ?, ?)
            """,
            (
                "retained-availability",
                staff_id,
                "2026-12-26T08:00:00Z",
                "2026-12-26T16:00:00Z",
                1,
            ),
        )

    headers = {"X-API-Key": ADMIN_KEY}
    first = client.delete(f"/caretaker/{staff_id}", headers=headers)
    repeated = client.delete(f"/caretaker/{staff_id}", headers=headers)
    with database.transaction() as connection:
        employee = connection.execute(
            "SELECT * FROM employees WHERE staff_id = ?", (staff_id,)
        ).fetchone()
        retained = {
            table: connection.execute(
                f"SELECT COUNT(*) AS count FROM {table} WHERE staff_id = ?",
                (staff_id,),
            ).fetchone()["count"]
            for table in ("shifts", "coverage_cases", "call_offs", "availability")
        }
        audit_count = connection.execute(
            """
            SELECT COUNT(*) AS count FROM audit_events
            WHERE action = 'deactivate' AND staff_id = ?
            """,
            (staff_id,),
        ).fetchone()["count"]

    assert first.status_code == 200
    assert repeated.status_code == 200
    assert employee["staff_id"] == staff_id
    assert employee["active"] == 0
    assert employee["contact_allowed"] == 0
    assert employee["staff_mobile_number"] is None
    assert retained == {
        "shifts": 1,
        "coverage_cases": 1,
        "call_offs": 1,
        "availability": 1,
    }
    assert audit_count == 1


def test_concurrent_updates_cannot_assign_same_mobile_number(
    settings, caretaker_payload
):
    first_settings = settings
    second_settings = Settings(
        database_path=settings.database_path,
        carecenter_id=settings.carecenter_id,
        carecenter_display_name=settings.carecenter_display_name,
        carecenter_timezone=settings.carecenter_timezone,
        service_api_key=settings.service_api_key,
        administrator_api_key=settings.administrator_api_key,
    )
    with TestClient(create_app(first_settings)) as first_client:
        first_id = create_caretaker(first_client, caretaker_payload)
    with TestClient(create_app(second_settings)) as second_client:
        second_id = create_caretaker(
            second_client,
            {
                **caretaker_payload,
                "employee_code": "DEMO-002",
                "staff_mobile_number": "+12025550102",
            },
        )
    update_payloads = [
        {
            **caretaker_payload,
            "employee_code": "DEMO-001",
            "staff_mobile_number": "+12025550103",
        },
        {
            **caretaker_payload,
            "employee_code": "DEMO-002",
            "staff_mobile_number": "202-555-0103",
        },
    ]
    app_a = create_app(settings)
    app_b = create_app(settings)

    with TestClient(app_a) as client_a, TestClient(app_b) as client_b:
        requests = [
            (client_a, first_id, update_payloads[0]),
            (client_b, second_id, update_payloads[1]),
        ]

        def update(request):
            client, staff_id, payload = request
            response = client.put(
                f"/caretaker/{staff_id}",
                headers={"X-API-Key": ADMIN_KEY},
                json=payload,
            )
            return response.status_code

        with ThreadPoolExecutor(max_workers=2) as executor:
            statuses = list(executor.map(update, requests))

    assert sorted(statuses) == [200, 409]
    database = Database(settings.database_path)
    with database.transaction() as connection:
        duplicate_count = connection.execute(
            "SELECT COUNT(*) AS count FROM employees WHERE staff_mobile_number = ?",
            ("+12025550103",),
        ).fetchone()["count"]

    assert duplicate_count == 1


def test_failed_update_and_deactivation_roll_back_without_audit(
    client, database, caretaker_payload
):
    staff_id = create_caretaker(client, caretaker_payload)
    with database.transaction() as connection:
        connection.execute(
            """
            CREATE TRIGGER reject_employee_update
            BEFORE UPDATE ON employees
            BEGIN
                SELECT RAISE(ABORT, 'simulated write failure');
            END
            """
        )

    update = client.put(
        f"/caretaker/{staff_id}",
        headers={"X-API-Key": ADMIN_KEY},
        json={**caretaker_payload, "display_name": "Should Not Persist"},
    )
    deletion = client.delete(
        f"/caretaker/{staff_id}",
        headers={"X-API-Key": ADMIN_KEY},
    )
    with database.transaction() as connection:
        employee = connection.execute(
            "SELECT * FROM employees WHERE staff_id = ?", (staff_id,)
        ).fetchone()
        audit_count = connection.execute(
            """
            SELECT COUNT(*) AS count FROM audit_events
            WHERE staff_id = ? AND action IN ('update', 'deactivate')
            """,
            (staff_id,),
        ).fetchone()["count"]

    assert update.status_code == 503
    assert deletion.status_code == 503
    assert employee["display_name"] == "Demo Caretaker"
    assert employee["active"] == 1
    assert employee["staff_mobile_number"] == "+12025550101"
    assert audit_count == 0
