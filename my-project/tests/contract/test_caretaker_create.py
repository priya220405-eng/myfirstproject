def test_admin_can_create_caretaker_as_json(client, caretaker_payload):
    response = client.post(
        "/caretaker",
        headers={"X-API-Key": "test-administrator-key"},
        json=caretaker_payload,
    )

    assert response.status_code == 201
    body = response.json()
    assert body["caretaker"]["staff_id"]
    assert body["caretaker"]["staff_mobile_number"] == "+12025550101"
    assert body["availability"] == []
    assert body["shifts"] == []


def test_admin_can_create_caretaker_without_a_mobile_number(
    client, caretaker_payload
):
    payload = dict(caretaker_payload)
    payload.pop("staff_mobile_number")

    response = client.post(
        "/caretaker",
        headers={"X-API-Key": "test-administrator-key"},
        json=payload,
    )

    assert response.status_code == 201
    assert response.json()["caretaker"]["staff_mobile_number"] is None


def test_service_key_cannot_create_caretaker(client, caretaker_payload):
    response = client.post(
        "/caretaker",
        headers={"X-API-Key": "test-service-key"},
        json=caretaker_payload,
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "forbidden"


def test_missing_or_invalid_key_is_rejected(client, caretaker_payload):
    missing = client.post("/caretaker", json=caretaker_payload)
    invalid = client.post(
        "/caretaker",
        headers={"X-API-Key": "invalid-key"},
        json=caretaker_payload,
    )

    assert missing.status_code == 401
    assert invalid.status_code == 401
    assert missing.json()["error"]["code"] == "unauthorized"


def test_invalid_request_returns_safe_json_error(client, caretaker_payload):
    payload = {**caretaker_payload, "staff_mobile_number": "+442079460018"}
    response = client.post(
        "/caretaker",
        headers={"X-API-Key": "test-administrator-key"},
        json=payload,
    )

    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/json")
    assert "+442079460018" not in response.text


def test_whitespace_only_required_fields_are_validation_errors(
    client, caretaker_payload
):
    response = client.post(
        "/caretaker",
        headers={"X-API-Key": "test-administrator-key"},
        json={**caretaker_payload, "display_name": "   "},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_unknown_carecenter_and_unsupported_fields_are_rejected(
    client, caretaker_payload
):
    unknown_carecenter = client.post(
        "/caretaker",
        headers={"X-API-Key": "test-administrator-key"},
        json={**caretaker_payload, "carecenter_id": "unknown"},
    )
    unsupported = client.post(
        "/caretaker",
        headers={"X-API-Key": "test-administrator-key"},
        json={**caretaker_payload, "staff_id": "caller-controlled"},
    )

    assert unknown_carecenter.status_code == 422
    assert unsupported.status_code == 422


def test_duplicate_employee_code_returns_conflict(client, caretaker_payload):
    headers = {"X-API-Key": "test-administrator-key"}
    first = client.post("/caretaker", headers=headers, json=caretaker_payload)
    second = client.post(
        "/caretaker",
        headers=headers,
        json={**caretaker_payload, "employee_code": "DEMO-001", "staff_mobile_number": None},
    )

    assert first.status_code == 201
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "duplicate_employee_code"
