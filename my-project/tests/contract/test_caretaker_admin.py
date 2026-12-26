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


def test_update_replaces_profile_without_changing_staff_id(
    client, caretaker_payload
):
    staff_id = create_caretaker(client, caretaker_payload)
    update = {
        **caretaker_payload,
        "display_name": "Updated Demo Caretaker",
        "employee_code": "DEMO-UPDATED",
        "staff_mobile_number": "202-555-0103",
        "roles": ["caregiver", "medication-aide"],
        "contact_allowed": True,
    }

    response = client.put(
        f"/caretaker/{staff_id}",
        headers={"X-API-Key": ADMIN_KEY},
        json=update,
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/json")
    body = response.json()
    assert body["caretaker"]["staff_id"] == staff_id
    assert body["caretaker"]["display_name"] == "Updated Demo Caretaker"
    assert body["caretaker"]["staff_mobile_number"] == "+12025550103"
    assert body["caretaker"]["roles"] == ["caregiver", "medication-aide"]


def test_service_key_cannot_update_or_delete(client, caretaker_payload):
    staff_id = create_caretaker(client, caretaker_payload)
    update = client.put(
        f"/caretaker/{staff_id}",
        headers={"X-API-Key": SERVICE_KEY},
        json=caretaker_payload,
    )
    delete = client.delete(
        f"/caretaker/{staff_id}",
        headers={"X-API-Key": SERVICE_KEY},
    )

    assert update.status_code == 403
    assert delete.status_code == 403
    assert update.json()["error"]["code"] == "forbidden"
    assert delete.json()["error"]["code"] == "forbidden"


def test_update_rejects_duplicate_number_and_caller_supplied_staff_id(
    client, caretaker_payload
):
    create_caretaker(client, caretaker_payload)
    second_staff_id = create_caretaker(
        client,
        {
            **caretaker_payload,
            "employee_code": "DEMO-002",
            "staff_mobile_number": "+12025550102",
        },
    )
    duplicate = client.put(
        f"/caretaker/{second_staff_id}",
        headers={"X-API-Key": ADMIN_KEY},
        json={**caretaker_payload, "employee_code": "DEMO-002"},
    )
    caller_id = client.put(
        f"/caretaker/{second_staff_id}",
        headers={"X-API-Key": ADMIN_KEY},
        json={
            **caretaker_payload,
            "employee_code": "DEMO-002",
            "staff_id": "caller-selected-id",
        },
    )

    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "duplicate_mobile_number"
    assert caller_id.status_code == 422


def test_admin_delete_is_idempotent_and_lookup_returns_not_found(
    client, caretaker_payload
):
    staff_id = create_caretaker(client, caretaker_payload)
    headers = {"X-API-Key": ADMIN_KEY}

    first = client.delete(f"/caretaker/{staff_id}", headers=headers)
    repeated = client.delete(f"/caretaker/{staff_id}", headers=headers)
    lookup = client.get(
        "/caretaker?staff_mobile_number=%2B12025550101",
        headers={"X-API-Key": SERVICE_KEY},
    )

    assert first.status_code == 200
    assert first.json() == {
        "staff_id": staff_id,
        "status": "deactivated",
        "active": False,
        "contact_allowed": False,
    }
    assert repeated.status_code == 200
    assert repeated.json() == first.json()
    assert lookup.status_code == 404


def test_admin_operations_return_not_found_for_unknown_staff_id(
    client, caretaker_payload
):
    update = client.put(
        "/caretaker/unknown-staff",
        headers={"X-API-Key": ADMIN_KEY},
        json=caretaker_payload,
    )
    delete = client.delete(
        "/caretaker/unknown-staff",
        headers={"X-API-Key": ADMIN_KEY},
    )

    assert update.status_code == 404
    assert delete.status_code == 404
    assert update.json()["error"]["code"] == "not_found"
    assert delete.json()["error"]["code"] == "not_found"


@pytest.mark.parametrize("method", ["put", "delete"])
def test_admin_operations_reject_missing_or_invalid_key(
    client, caretaker_payload, method
):
    staff_id = create_caretaker(client, caretaker_payload)
    url = f"/caretaker/{staff_id}"
    request = getattr(client, method)

    missing = request(url, json=caretaker_payload) if method == "put" else request(url)
    invalid = (
        request(url, headers={"X-API-Key": "invalid-key"}, json=caretaker_payload)
        if method == "put"
        else request(url, headers={"X-API-Key": "invalid-key"})
    )

    assert missing.status_code == 401
    assert invalid.status_code == 401
    assert missing.json()["error"]["code"] == "unauthorized"
