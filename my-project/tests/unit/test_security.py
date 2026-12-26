import pytest

from shiftsaver_voice_api.errors import APIError
from shiftsaver_voice_api.security.dependencies import (
    authenticate_api_key,
    require_administrator,
)


def test_authenticate_service_and_administrator_keys(settings):
    assert authenticate_api_key("test-service-key", settings) == "service"
    assert authenticate_api_key("test-administrator-key", settings) == "administrator"


@pytest.mark.parametrize("key", [None, "", "invalid-key", "非ASCII-key"])
def test_authenticate_rejects_missing_or_invalid_key(settings, key):
    with pytest.raises(APIError) as exc_info:
        authenticate_api_key(key, settings)

    assert exc_info.value.status_code == 401


def test_service_key_cannot_manage_records():
    with pytest.raises(APIError) as exc_info:
        require_administrator("service")

    assert exc_info.value.status_code == 403


def test_administrator_key_can_manage_records():
    assert require_administrator("administrator") == "administrator"
