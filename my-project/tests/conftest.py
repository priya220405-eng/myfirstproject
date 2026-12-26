import pytest
from fastapi.testclient import TestClient

from shiftsaver_voice_api.config import Settings
from shiftsaver_voice_api.database.connection import Database
from shiftsaver_voice_api.main import create_app


@pytest.fixture
def database(settings):
    database = Database(settings.database_path)
    database.initialize(
        carecenter_id=settings.carecenter_id,
        display_name=settings.carecenter_display_name,
        timezone=settings.carecenter_timezone,
    )
    return database


@pytest.fixture
def settings(tmp_path):
    return Settings(
        database_path=tmp_path / "caretaker.sqlite3",
        carecenter_id="demo-carecenter-001",
        carecenter_display_name="Demo Carecenter",
        carecenter_timezone="UTC",
        service_api_key="test-service-key",
        administrator_api_key="test-administrator-key",
    )


@pytest.fixture
def client(settings):
    with TestClient(create_app(settings)) as test_client:
        yield test_client


@pytest.fixture
def caretaker_payload():
    return {
        "carecenter_id": "demo-carecenter-001",
        "display_name": "Demo Caretaker",
        "employee_code": "DEMO-001",
        "staff_mobile_number": "+12025550101",
        "roles": ["caregiver"],
        "qualifications": [],
        "certifications": [],
        "active": True,
        "contact_allowed": False,
        "weekly_hours_limit": None,
        "overtime_limit": None,
    }
