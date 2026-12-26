import hmac
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


class ConfigurationError(ValueError):
    """Raised when required runtime configuration is absent or invalid."""


@dataclass(frozen=True, slots=True)
class Settings:
    database_path: Path
    carecenter_id: str
    carecenter_display_name: str
    carecenter_timezone: str
    service_api_key: str
    administrator_api_key: str

    def __post_init__(self) -> None:
        if str(self.database_path) == ":memory:":
            raise ConfigurationError(
                "CARETAKER_DATABASE_PATH must identify a persistent SQLite file."
            )
        required = {
            "CARETAKER_DATABASE_PATH": str(self.database_path),
            "CARETAKER_CARECENTER_ID": self.carecenter_id,
            "CARETAKER_CARECENTER_DISPLAY_NAME": self.carecenter_display_name,
            "CARETAKER_CARECENTER_TIMEZONE": self.carecenter_timezone,
            "CARETAKER_SERVICE_API_KEY": self.service_api_key,
            "CARETAKER_ADMIN_API_KEY": self.administrator_api_key,
        }
        missing = [name for name, value in required.items() if not value.strip()]
        if missing:
            raise ConfigurationError(
                "Missing required configuration: " + ", ".join(missing)
            )
        if hmac.compare_digest(
            self.service_api_key.encode("utf-8"),
            self.administrator_api_key.encode("utf-8"),
        ):
            raise ConfigurationError(
                "Service and administrator API keys must be distinct."
            )
        try:
            ZoneInfo(self.carecenter_timezone)
        except (ZoneInfoNotFoundError, ValueError) as error:
            raise ConfigurationError(
                "CARETAKER_CARECENTER_TIMEZONE must be a valid IANA timezone."
            ) from error

    @classmethod
    def from_env(
        cls, environ: Mapping[str, str] | None = None
    ) -> "Settings":
        values = os.environ if environ is None else environ
        names = (
            "CARETAKER_DATABASE_PATH",
            "CARETAKER_CARECENTER_ID",
            "CARETAKER_CARECENTER_DISPLAY_NAME",
            "CARETAKER_CARECENTER_TIMEZONE",
            "CARETAKER_SERVICE_API_KEY",
            "CARETAKER_ADMIN_API_KEY",
        )
        missing = [name for name in names if not values.get(name, "").strip()]
        if missing:
            raise ConfigurationError(
                "Missing required configuration: " + ", ".join(missing)
            )
        return cls(
            database_path=Path(values["CARETAKER_DATABASE_PATH"]),
            carecenter_id=values["CARETAKER_CARECENTER_ID"],
            carecenter_display_name=values["CARETAKER_CARECENTER_DISPLAY_NAME"],
            carecenter_timezone=values["CARETAKER_CARECENTER_TIMEZONE"],
            service_api_key=values["CARETAKER_SERVICE_API_KEY"],
            administrator_api_key=values["CARETAKER_ADMIN_API_KEY"],
        )
