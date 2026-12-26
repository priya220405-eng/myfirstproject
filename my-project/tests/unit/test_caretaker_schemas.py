import pytest
from pydantic import ValidationError

from shiftsaver_voice_api.schemas.caretaker import CaretakerWrite


def test_caretaker_write_accepts_required_fields_and_optional_mobile(caretaker_payload):
    payload = dict(caretaker_payload)
    payload.pop("staff_mobile_number")

    caretaker = CaretakerWrite.model_validate(payload)

    assert caretaker.staff_mobile_number is None
    assert caretaker.certifications == []


def test_caretaker_write_rejects_missing_required_fields(caretaker_payload):
    payload = dict(caretaker_payload)
    del payload["employee_code"]

    with pytest.raises(ValidationError):
        CaretakerWrite.model_validate(payload)


def test_caretaker_write_rejects_unsupported_fields(caretaker_payload):
    payload = {**caretaker_payload, "staff_id": "caller-controlled"}

    with pytest.raises(ValidationError):
        CaretakerWrite.model_validate(payload)


def test_caretaker_write_rejects_non_string_list_values(caretaker_payload):
    payload = {**caretaker_payload, "roles": [42]}

    with pytest.raises(ValidationError):
        CaretakerWrite.model_validate(payload)


@pytest.mark.parametrize("field", ["carecenter_id", "display_name", "employee_code"])
def test_caretaker_write_rejects_whitespace_only_required_strings(
    caretaker_payload, field
):
    payload = {**caretaker_payload, field: "   "}

    with pytest.raises(ValidationError):
        CaretakerWrite.model_validate(payload)
