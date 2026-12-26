from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CaretakerWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")

    carecenter_id: str = Field(min_length=1)
    display_name: str = Field(min_length=1)
    employee_code: str = Field(min_length=1)
    staff_mobile_number: str | None = None
    roles: list[str]
    qualifications: list[str]
    certifications: list[str]
    active: bool
    contact_allowed: bool
    weekly_hours_limit: float | None = Field(default=None, ge=0)
    overtime_limit: float | None = Field(default=None, ge=0)

    @field_validator("carecenter_id", "display_name", "employee_code", mode="before")
    @classmethod
    def trim_required_strings(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class Caretaker(CaretakerWrite):
    staff_id: str = Field(min_length=1)


class Availability(BaseModel):
    availability_id: str
    starts_at: datetime
    ends_at: datetime
    available: bool


class Shift(BaseModel):
    shift_id: str
    carecenter_id: str
    work_date: date
    role: str
    required_qualifications: list[str]
    starts_at: datetime
    ends_at: datetime
    status: Literal["scheduled", "open", "filled", "unresolved"]


class CaretakerProfileResponse(BaseModel):
    caretaker: Caretaker
    availability: list[Availability]
    shifts: list[Shift]


class DeactivationResponse(BaseModel):
    staff_id: str
    status: Literal["deactivated"]
    active: Literal[False]
    contact_allowed: Literal[False]
