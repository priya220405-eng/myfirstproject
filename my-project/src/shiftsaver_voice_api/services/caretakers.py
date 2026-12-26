import json
import sqlite3
from datetime import datetime
from uuid import uuid4
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from shiftsaver_voice_api.audit import append_audit_event
from shiftsaver_voice_api.database.connection import Database
from shiftsaver_voice_api.errors import APIError
from shiftsaver_voice_api.repositories.caretakers import (
    DuplicateEmployeeCodeError,
    DuplicateMobileNumberError,
    carecenter_exists,
    deactivate_employee,
    find_active_caretaker_by_mobile,
    find_caretaker_by_staff_id,
    insert_caretaker,
    list_availability_for_staff,
    list_scheduled_shifts_for_staff,
    replace_caretaker,
)
from shiftsaver_voice_api.schemas.caretaker import (
    Availability,
    Caretaker,
    CaretakerProfileResponse,
    CaretakerWrite,
    DeactivationResponse,
    Shift,
)
from shiftsaver_voice_api.services.phone_numbers import (
    InvalidMobileNumber,
    normalize_us_mobile_number,
)


def create_caretaker(
    database: Database,
    caretaker: CaretakerWrite,
    *,
    actor_role: str,
) -> CaretakerProfileResponse:
    try:
        normalized_mobile_number = (
            normalize_us_mobile_number(caretaker.staff_mobile_number)
            if caretaker.staff_mobile_number is not None
            else None
        )
    except InvalidMobileNumber as error:
        raise APIError(422, "invalid_mobile_number", str(error)) from error

    staff_id = str(uuid4())
    try:
        with database.transaction(immediate=True) as connection:
            if not carecenter_exists(connection, caretaker.carecenter_id):
                raise APIError(422, "unknown_carecenter", "Unknown Carecenter.")
            insert_caretaker(
                connection,
                staff_id=staff_id,
                caretaker=caretaker,
                normalized_mobile_number=normalized_mobile_number,
            )
            append_audit_event(
                connection,
                actor_role=actor_role,
                action="create",
                staff_id=staff_id,
                outcome="success",
            )
    except DuplicateEmployeeCodeError as error:
        raise APIError(
            409, "duplicate_employee_code", "Employee code already exists."
        ) from error
    except DuplicateMobileNumberError as error:
        raise APIError(
            409, "duplicate_mobile_number", "Mobile number already exists."
        ) from error
    except sqlite3.Error as error:
        raise APIError(
            503, "database_unavailable", "The database operation could not be completed."
        ) from error

    saved_caretaker = Caretaker(
        staff_id=staff_id,
        **caretaker.model_dump(exclude={"staff_mobile_number"}),
        staff_mobile_number=normalized_mobile_number,
    )
    return CaretakerProfileResponse(
        caretaker=saved_caretaker,
        availability=[],
        shifts=[],
    )


def _string_array(value: str) -> list[str]:
    items = json.loads(value)
    if not isinstance(items, list) or any(not isinstance(item, str) for item in items):
        raise ValueError("Stored list data is invalid.")
    return items


def _local_datetime(value: str, timezone: ZoneInfo) -> datetime:
    normalized = value[:-1] + "+00:00" if value.endswith("Z") else value
    instant = datetime.fromisoformat(normalized)
    if instant.tzinfo is None:
        raise ValueError("Stored timestamp has no timezone.")
    return instant.astimezone(timezone)


def _profile_from_rows(
    employee: sqlite3.Row,
    availability_rows: list[sqlite3.Row],
    shift_rows: list[sqlite3.Row],
) -> CaretakerProfileResponse:
    try:
        timezone = ZoneInfo(employee["carecenter_timezone"])
        caretaker = Caretaker(
            staff_id=employee["staff_id"],
            carecenter_id=employee["carecenter_id"],
            display_name=employee["display_name"],
            employee_code=employee["employee_code"],
            staff_mobile_number=employee["staff_mobile_number"],
            roles=_string_array(employee["roles"]),
            qualifications=_string_array(employee["qualifications"]),
            certifications=_string_array(employee["certifications"]),
            active=bool(employee["active"]),
            contact_allowed=bool(employee["contact_allowed"]),
            weekly_hours_limit=employee["weekly_hours_limit"],
            overtime_limit=employee["overtime_limit"],
        )
        availability = [
            Availability(
                availability_id=row["availability_id"],
                starts_at=_local_datetime(row["starts_at"], timezone),
                ends_at=_local_datetime(row["ends_at"], timezone),
                available=bool(row["available"]),
            )
            for row in availability_rows
        ]
        shifts = [
            Shift(
                shift_id=row["shift_id"],
                carecenter_id=row["carecenter_id"],
                work_date=row["work_date"],
                role=row["role"],
                required_qualifications=_string_array(
                    row["required_qualifications"]
                ),
                starts_at=_local_datetime(row["starts_at"], timezone),
                ends_at=_local_datetime(row["ends_at"], timezone),
                status=row["status"],
            )
            for row in shift_rows
        ]
    except (ValueError, ZoneInfoNotFoundError) as error:
        raise APIError(
            500, "stored_data_invalid", "Stored caretaker data is invalid."
        ) from error

    return CaretakerProfileResponse(
        caretaker=caretaker,
        availability=availability,
        shifts=shifts,
    )


def lookup_caretaker(
    database: Database,
    mobile_number: str,
    *,
    actor_role: str,
) -> CaretakerProfileResponse:
    try:
        normalized_mobile_number = normalize_us_mobile_number(mobile_number)
    except InvalidMobileNumber as error:
        raise APIError(422, "invalid_mobile_number", str(error)) from error

    try:
        with database.transaction(immediate=True) as connection:
            employee = find_active_caretaker_by_mobile(
                connection, normalized_mobile_number
            )
            if employee is None:
                append_audit_event(
                    connection,
                    actor_role=actor_role,
                    action="read",
                    staff_id=None,
                    outcome="failure",
                )
                profile = None
            else:
                availability_rows = list_availability_for_staff(
                    connection, employee["staff_id"]
                )
                shift_rows = list_scheduled_shifts_for_staff(
                    connection, employee["staff_id"]
                )
                profile = _profile_from_rows(
                    employee, availability_rows, shift_rows
                )
                append_audit_event(
                    connection,
                    actor_role=actor_role,
                    action="read",
                    staff_id=employee["staff_id"],
                    outcome="success",
                )
    except sqlite3.Error as error:
        raise APIError(
            503, "database_unavailable", "The database operation could not be completed."
        ) from error

    if profile is None:
        raise APIError(404, "not_found", "Active caretaker not found.")
    return profile


def update_caretaker(
    database: Database,
    staff_id: str,
    caretaker: CaretakerWrite,
    *,
    actor_role: str,
) -> CaretakerProfileResponse:
    try:
        normalized_mobile_number = (
            normalize_us_mobile_number(caretaker.staff_mobile_number)
            if caretaker.staff_mobile_number is not None
            else None
        )
    except InvalidMobileNumber as error:
        raise APIError(422, "invalid_mobile_number", str(error)) from error

    try:
        with database.transaction(immediate=True) as connection:
            if find_caretaker_by_staff_id(connection, staff_id) is None:
                raise APIError(404, "not_found", "Caretaker not found.")
            if not carecenter_exists(connection, caretaker.carecenter_id):
                raise APIError(422, "unknown_carecenter", "Unknown Carecenter.")
            replace_caretaker(
                connection,
                staff_id=staff_id,
                caretaker=caretaker,
                normalized_mobile_number=normalized_mobile_number,
            )
            employee = find_caretaker_by_staff_id(connection, staff_id)
            if employee is None:
                raise APIError(404, "not_found", "Caretaker not found.")
            profile = _profile_from_rows(
                employee,
                list_availability_for_staff(connection, staff_id),
                list_scheduled_shifts_for_staff(connection, staff_id),
            )
            append_audit_event(
                connection,
                actor_role=actor_role,
                action="update",
                staff_id=staff_id,
                outcome="success",
            )
    except DuplicateEmployeeCodeError as error:
        raise APIError(
            409, "duplicate_employee_code", "Employee code already exists."
        ) from error
    except DuplicateMobileNumberError as error:
        raise APIError(
            409, "duplicate_mobile_number", "Mobile number already exists."
        ) from error
    except sqlite3.Error as error:
        raise APIError(
            503, "database_unavailable", "The database operation could not be completed."
        ) from error

    return profile


def deactivate_caretaker(
    database: Database,
    staff_id: str,
    *,
    actor_role: str,
) -> DeactivationResponse:
    try:
        with database.transaction(immediate=True) as connection:
            employee = find_caretaker_by_staff_id(connection, staff_id)
            if employee is None:
                raise APIError(404, "not_found", "Caretaker not found.")
            if deactivate_employee(connection, staff_id):
                append_audit_event(
                    connection,
                    actor_role=actor_role,
                    action="deactivate",
                    staff_id=staff_id,
                    outcome="success",
                )
    except sqlite3.Error as error:
        raise APIError(
            503, "database_unavailable", "The database operation could not be completed."
        ) from error

    return DeactivationResponse(
        staff_id=staff_id,
        status="deactivated",
        active=False,
        contact_allowed=False,
    )
