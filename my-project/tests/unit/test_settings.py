import pytest

from shiftsaver_voice_api.config import ConfigurationError, Settings


def valid_environment(tmp_path):
    return {
        "CARETAKER_DATABASE_PATH": str(tmp_path / "caretaker.sqlite3"),
        "CARETAKER_CARECENTER_ID": "demo-carecenter-001",
        "CARETAKER_CARECENTER_DISPLAY_NAME": "Demo Carecenter",
        "CARETAKER_CARECENTER_TIMEZONE": "UTC",
        "CARETAKER_SERVICE_API_KEY": "service-secret",
        "CARETAKER_ADMIN_API_KEY": "administrator-secret",
    }


def test_settings_load_required_values(tmp_path):
    settings = Settings.from_env(valid_environment(tmp_path))

    assert settings.database_path == tmp_path / "caretaker.sqlite3"
    assert settings.carecenter_id == "demo-carecenter-001"
    assert settings.carecenter_timezone == "UTC"


def test_settings_fail_when_required_value_is_missing(tmp_path):
    environment = valid_environment(tmp_path)
    del environment["CARETAKER_ADMIN_API_KEY"]

    with pytest.raises(ConfigurationError, match="CARETAKER_ADMIN_API_KEY"):
        Settings.from_env(environment)


def test_settings_reject_identical_service_and_administrator_keys(tmp_path):
    environment = valid_environment(tmp_path)
    environment["CARETAKER_ADMIN_API_KEY"] = environment[
        "CARETAKER_SERVICE_API_KEY"
    ]

    with pytest.raises(ConfigurationError, match="must be distinct"):
        Settings.from_env(environment)


def test_settings_reject_invalid_timezone(tmp_path):
    environment = valid_environment(tmp_path)
    environment["CARETAKER_CARECENTER_TIMEZONE"] = "Not/A_Timezone"

    with pytest.raises(ConfigurationError, match="timezone"):
        Settings.from_env(environment)


def test_settings_reject_in_memory_database(tmp_path):
    environment = valid_environment(tmp_path)
    environment["CARETAKER_DATABASE_PATH"] = ":memory:"

    with pytest.raises(ConfigurationError, match="persistent SQLite file"):
        Settings.from_env(environment)
