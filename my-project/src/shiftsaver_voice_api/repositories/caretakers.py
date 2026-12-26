import json
import sqlite3

from shiftsaver_voice_api.schemas.caretaker import CaretakerWrite


class DuplicateEmployeeCodeError(Exception):
    pass


class DuplicateMobileNumberError(Exception):
    pass


def _raise_for_unique_conflict(error: sqlite3.IntegrityError) -> None:
    message = str(error)
    if "employees.employee_code" in message:
        raise DuplicateEmployeeCodeError from error
    if "employees.staff_mobile_number" in message:
        raise DuplicateMobileNumberError from error


def carecenter_exists(connection: sqlite3.Connection, carecenter_id: str) -> bool:
    return (
        connection.execute(
            "SELECT 1 FROM carecenters WHERE carecenter_id = ?", (carecenter_id,)
        ).fetchone()
        is not None
    )


def find_active_caretaker_by_mobile(
    connection: sqlite3.Connection, mobile_number: str
) -> sqlite3.Row | None:
    return connection.execute(
        """
        SELECT employees.*, carecenters.timezone AS carecenter_timezone
        FROM employees
        JOIN carecenters
          ON carecenters.carecenter_id = employees.carecenter_id
        WHERE employees.staff_mobile_number = ?
          AND employees.active = 1
        """,
        (mobile_number,),
    ).fetchone()


def find_caretaker_by_staff_id(
    connection: sqlite3.Connection, staff_id: str
) -> sqlite3.Row | None:
    return connection.execute(
        """
        SELECT employees.*, carecenters.timezone AS carecenter_timezone
        FROM employees
        JOIN carecenters
          ON carecenters.carecenter_id = employees.carecenter_id
        WHERE employees.staff_id = ?
        """,
        (staff_id,),
    ).fetchone()


def list_availability_for_staff(
    connection: sqlite3.Connection, staff_id: str
) -> list[sqlite3.Row]:
    return connection.execute(
        """
        SELECT availability_id, starts_at, ends_at, available
        FROM availability
        WHERE staff_id = ?
        ORDER BY starts_at, availability_id
        """,
        (staff_id,),
    ).fetchall()


def list_scheduled_shifts_for_staff(
    connection: sqlite3.Connection, staff_id: str
) -> list[sqlite3.Row]:
    return connection.execute(
        """
        SELECT
            shift_id, carecenter_id, work_date, role, required_qualifications,
            starts_at, ends_at, status
        FROM shifts
        WHERE staff_id = ?
          AND status = 'scheduled'
        ORDER BY starts_at, shift_id
        """,
        (staff_id,),
    ).fetchall()


def insert_caretaker(
    connection: sqlite3.Connection,
    *,
    staff_id: str,
    caretaker: CaretakerWrite,
    normalized_mobile_number: str | None,
) -> None:
    values = caretaker.model_dump()
    try:
        connection.execute(
            """
            INSERT INTO employees (
                staff_id, carecenter_id, display_name, employee_code,
                staff_mobile_number, roles, qualifications, certifications,
                active, contact_allowed, weekly_hours_limit, overtime_limit
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                staff_id,
                values["carecenter_id"],
                values["display_name"],
                values["employee_code"],
                normalized_mobile_number,
                json.dumps(values["roles"], separators=(",", ":")),
                json.dumps(values["qualifications"], separators=(",", ":")),
                json.dumps(values["certifications"], separators=(",", ":")),
                int(values["active"]),
                int(values["contact_allowed"]),
                values["weekly_hours_limit"],
                values["overtime_limit"],
            ),
        )
    except sqlite3.IntegrityError as error:
        _raise_for_unique_conflict(error)
        raise


def replace_caretaker(
    connection: sqlite3.Connection,
    *,
    staff_id: str,
    caretaker: CaretakerWrite,
    normalized_mobile_number: str | None,
) -> None:
    values = caretaker.model_dump()
    try:
        connection.execute(
            """
            UPDATE employees
            SET carecenter_id = ?,
                display_name = ?,
                employee_code = ?,
                staff_mobile_number = ?,
                roles = ?,
                qualifications = ?,
                certifications = ?,
                active = ?,
                contact_allowed = ?,
                weekly_hours_limit = ?,
                overtime_limit = ?
            WHERE staff_id = ?
            """,
            (
                values["carecenter_id"],
                values["display_name"],
                values["employee_code"],
                normalized_mobile_number,
                json.dumps(values["roles"], separators=(",", ":")),
                json.dumps(values["qualifications"], separators=(",", ":")),
                json.dumps(values["certifications"], separators=(",", ":")),
                int(values["active"]),
                int(values["contact_allowed"]),
                values["weekly_hours_limit"],
                values["overtime_limit"],
                staff_id,
            ),
        )
    except sqlite3.IntegrityError as error:
        _raise_for_unique_conflict(error)
        raise


def deactivate_employee(connection: sqlite3.Connection, staff_id: str) -> bool:
    cursor = connection.execute(
        """
        UPDATE employees
        SET active = 0, contact_allowed = 0, staff_mobile_number = NULL
        WHERE staff_id = ?
          AND (active != 0 OR contact_allowed != 0 OR staff_mobile_number IS NOT NULL)
        """,
        (staff_id,),
    )
    return cursor.rowcount == 1
