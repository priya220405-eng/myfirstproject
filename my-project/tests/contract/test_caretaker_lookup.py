import pytest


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


@pytest.mark.parametrize("api_key", [ADMIN_KEY, SERVICE_KEY])
def test_service_and_admin_can_lookup_by_encoded_e164_number(
    client, caretaker_payload, api_key
):
    create_caretaker(client, caretaker_payload)

    response = client.get(
        "/caretaker?staff_mobile_number=%2B12025550101",
        headers={"X-API-Key": api_key},
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/json")
    assert response.json()["caretaker"]["employee_code"] == "DEMO-001"
    assert response.json()["caretaker"]["staff_mobile_number"] == "+12025550101"
    assert response.json()["availability"] == []
    assert response.json()["shifts"] == []


def test_lookup_rejects_missing_or_invalid_api_key(client, caretaker_payload):
    create_caretaker(client, caretaker_payload)
    url = "/caretaker?staff_mobile_number=%2B12025550101"

    missing = client.get(url)
    invalid = client.get(url, headers={"X-API-Key": "invalid-key"})

    assert missing.status_code == 401
    assert invalid.status_code == 401
    assert missing.json()["error"]["code"] == "unauthorized"


def test_lookup_rejects_missing_mobile_number_as_json(client):
    response = client.get(
        "/caretaker",
        headers={"X-API-Key": SERVICE_KEY},
    )

    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/json")
    assert response.json()["error"]["code"] == "validation_error"


def test_lookup_rejects_invalid_number_without_echoing_it(client):
    invalid_number = "+442079460018"
    response = client.get(
        "/caretaker",
        params={"staff_mobile_number": invalid_number},
        headers={"X-API-Key": SERVICE_KEY},
    )

    assert response.status_code == 422
    assert invalid_number not in response.text
    assert response.json()["error"]["code"] == "invalid_mobile_number"


def test_lookup_returns_not_found_for_unknown_or_inactive_caretaker(
    client, database, caretaker_payload
):
    create_caretaker(client, caretaker_payload)
    unknown = client.get(
        "/caretaker",
        params={"staff_mobile_number": "+12025550102"},
        headers={"X-API-Key": SERVICE_KEY},
    )
    with database.transaction() as connection:
        connection.execute(
            "UPDATE employees SET active = 0 WHERE employee_code = ?",
            ("DEMO-001",),
        )
    inactive = client.get(
        "/caretaker",
        params={"staff_mobile_number": "+12025550101"},
        headers={"X-API-Key": SERVICE_KEY},
    )

    assert unknown.status_code == 404
    assert inactive.status_code == 404
    assert unknown.json()["error"]["code"] == "not_found"
    assert inactive.json()["error"]["code"] == "not_found"
    with database.transaction() as connection:
        failed_reads = connection.execute(
            """
            SELECT actor_role, staff_id, outcome
            FROM audit_events
            WHERE action = 'read'
            ORDER BY occurred_at, audit_id
            """
        ).fetchall()

    assert len(failed_reads) == 2
    assert all(event["actor_role"] == "service" for event in failed_reads)
    assert all(event["staff_id"] is None for event in failed_reads)
    assert all(event["outcome"] == "failure" for event in failed_reads)
