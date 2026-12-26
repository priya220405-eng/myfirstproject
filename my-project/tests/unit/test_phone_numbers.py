import pytest

from shiftsaver_voice_api.services.phone_numbers import (
    InvalidMobileNumber,
    normalize_us_mobile_number,
)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("202-555-0101", "+12025550101"),
        ("+1 202 555 0101", "+12025550101"),
        ("+12025550101", "+12025550101"),
    ],
)
def test_normalize_us_number_to_e164(value, expected):
    assert normalize_us_mobile_number(value) == expected


@pytest.mark.parametrize("value", ["not-a-number", "+442079460018", "123"])
def test_reject_invalid_or_non_us_number(value):
    with pytest.raises(InvalidMobileNumber):
        normalize_us_mobile_number(value)
