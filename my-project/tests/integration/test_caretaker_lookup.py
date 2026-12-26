import json
from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient

from shiftsaver_voice_api.config import Settings
from shiftsaver_voice_api.database.connection import Database
from shiftsaver_voice_api.main import create_app


ADMIN_KEY = "test-administrator-key"
SERVICE_KEY = "test-service-key"


def create_caretaker(client, payload):
    response = client.post(
        "/caretaker",
        headers={"X-API-Key": ADMIN_KEY},
        json=payload,
    )
    assert response.status_code == 201
    return response.json()["caretaker"]["staff_id"]


def insert_shift(
    connection,
    *,
    shift_id,
    staff_id,
    work_date,
    starts_at,
    ends_at,
    status="scheduled",
):
    connection.execute(
        """
        INSERT INTO shifts (
            shift_id, carecenter_id, staff_id, work_date, role,
            required_qualifications, starts_at, ends_at, status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            shift_id,
            "demo-carecenter-001",
            staff_id,
            work_date,
            "caregiver",
            json.dumps(["first-aid"]),
            starts_at,
            ends_at,
            status,
        ),
    )


def test_lookup_returns_only_matching_employee_schedule_and_no_history(
    client, database, caretaker_payload
):
    target_staff_id = create_caretaker(client, caretaker_payload)
    unrelated_staff_id = create_caretaker(
        client,
        {
            **caretaker_payload,
            "display_name": "Unrelated Caretaker",
            "employee_code": "DEMO-002",
            "staff_mobile_number": "+12025550102",
        },
    )
    with database.transaction() as connection:
        connection.executemany(
            """
            INSERT INTO availability (
                availability_id, staff_id, starts_at, ends_at, available
            ) VALUES (?, ?, ?, ?, ?)
            """,
            [
                (
                    "availability-target",
                    target_staff_id,
                    "2026-12-26T08:00:00Z",
                    "2026-12-26T16:00:00Z",
                    1,
                ),
                (
                    "availability-unrelated",
                    unrelated_staff_id,
                    "2026-12-27T08:00:00Z",
                    "2026-12-27T16:00:00Z",
                    1,
                ),
            ],
        )
        insert_shift(
            connection,
            shift_id="shift-target-scheduled",
            staff_id=target_staff_id,
            work_date="2026-12-28",
            starts_at="2026-12-28T08:00:00Z",
            ends_at="2026-12-28T16:00:00Z",
        )
        insert_shift(
            connection,
            shift_id="shift-target-open",
            staff_id=target_staff_id,
            work_date="2026-12-29",
            starts_at="2026-12-29T08:00:00Z",
            ends_at="2026-12-29T16:00:00Z",
            status="open",
        )
        insert_shift(
            connection,
            shift_id="shift-unrelated",
            staff_id=unrelated_staff_id,
            work_date="2026-12-30",
            starts_at="2026-12-30T08:00:00Z",
            ends_at="2026-12-30T16:00:00Z",
        )
        connection.execute(
            """
            INSERT INTO coverage_cases (
                case_id, source, source_event_key, staff_id, shift_id, state,
                opened_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "case-target",
                "phase1_simulation",
                "event-target",
                target_staff_id,
                "shift-target-scheduled",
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
                "calloff-target",
                "case-target",
                target_staff_id,
                "shift-target-scheduled",
                "2026-12-25T00:00:00Z",
                "calloff-key-target",
            ),
        )

    response = client.get(
        "/caretaker?staff_mobile_number=%2B12025550101",
        headers={"X-API-Key": SERVICE_KEY},
    )
    with database.transaction() as connection:
        read_event = connection.execute(
            """
            SELECT actor_role, action, staff_id, outcome
            FROM audit_events
            WHERE action = 'read'
            """
        ).fetchone()

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"caretaker", "availability", "shifts"}
    assert body["caretaker"]["staff_id"] == target_staff_id
    assert body["caretaker"]["display_name"] == "Demo Caretaker"
    assert [item["availability_id"] for item in body["availability"]] == [
        "availability-target"
    ]
    assert [item["shift_id"] for item in body["shifts"]] == [
        "shift-target-scheduled"
    ]
    assert "case-target" not in response.text
    assert "calloff-target" not in response.text
    assert "Unrelated Caretaker" not in response.text
    assert "shift-target-open" not in response.text
    assert "shift-unrelated" not in response.text
    assert read_event["actor_role"] == "service"
    assert read_event["staff_id"] == target_staff_id
    assert read_event["outcome"] == "success"


def test_lookup_matches_equivalent_phone_formats(client, caretaker_payload):
    create_caretaker(client, caretaker_payload)

    response = client.get(
        "/caretaker",
        params={"staff_mobile_number": "202-555-0101"},
        headers={"X-API-Key": SERVICE_KEY},
    )

    assert response.status_code == 200
    assert response.json()["caretaker"]["staff_mobile_number"] == "+12025550101"


def test_lookup_serializes_schedule_instants_in_carecenter_timezone(
    tmp_path, caretaker_payload
):
    settings = Settings(
        database_path=tmp_path / "timezone.sqlite3",
        carecenter_id="demo-carecenter-001",
        carecenter_display_name="Demo Carecenter",
        carecenter_timezone="America/New_York",
        service_api_key=SERVICE_KEY,
        administrator_api_key=ADMIN_KEY,
    )
    database = Database(settings.database_path)

    with TestClient(create_app(settings)) as client:
        staff_id = create_caretaker(client, caretaker_payload)
        with database.transaction() as connection:
            connection.execute(
                """
                INSERT INTO availability (
                    availability_id, staff_id, starts_at, ends_at, available
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (
                    "availability-timezone",
                    staff_id,
                    "2026-01-15T14:00:00Z",
                    "2026-01-15T22:00:00Z",
                    1,
                ),
            )
        response = client.get(
            "/caretaker?staff_mobile_number=%2B12025550101",
            headers={"X-API-Key": SERVICE_KEY},
        )

    assert response.status_code == 200
    starts_at = datetime.fromisoformat(response.json()["availability"][0]["starts_at"])
    assert starts_at == datetime(2026, 1, 15, 9, tzinfo=ZoneInfo("America/New_York"))
