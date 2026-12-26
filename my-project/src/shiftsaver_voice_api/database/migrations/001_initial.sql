CREATE TABLE IF NOT EXISTS carecenters (
    carecenter_id TEXT PRIMARY KEY,
    display_name TEXT NOT NULL CHECK (length(trim(display_name)) > 0),
    timezone TEXT NOT NULL CHECK (length(trim(timezone)) > 0)
);

CREATE TABLE IF NOT EXISTS employees (
    staff_id TEXT PRIMARY KEY,
    carecenter_id TEXT NOT NULL REFERENCES carecenters(carecenter_id) ON DELETE RESTRICT,
    display_name TEXT NOT NULL CHECK (length(trim(display_name)) > 0),
    employee_code TEXT NOT NULL UNIQUE CHECK (length(trim(employee_code)) > 0),
    staff_mobile_number TEXT UNIQUE,
    roles TEXT NOT NULL,
    qualifications TEXT NOT NULL,
    certifications TEXT NOT NULL,
    active INTEGER NOT NULL CHECK (active IN (0, 1)),
    contact_allowed INTEGER NOT NULL CHECK (contact_allowed IN (0, 1)),
    weekly_hours_limit REAL CHECK (weekly_hours_limit IS NULL OR weekly_hours_limit >= 0),
    overtime_limit REAL CHECK (overtime_limit IS NULL OR overtime_limit >= 0)
);

CREATE TABLE IF NOT EXISTS availability (
    availability_id TEXT PRIMARY KEY,
    staff_id TEXT NOT NULL REFERENCES employees(staff_id) ON DELETE RESTRICT,
    starts_at TEXT NOT NULL,
    ends_at TEXT NOT NULL,
    available INTEGER NOT NULL CHECK (available IN (0, 1)),
    CHECK (julianday(starts_at) < julianday(ends_at))
);

CREATE INDEX IF NOT EXISTS availability_staff_time
    ON availability(staff_id, starts_at, ends_at);

CREATE TABLE IF NOT EXISTS shifts (
    shift_id TEXT PRIMARY KEY,
    carecenter_id TEXT NOT NULL REFERENCES carecenters(carecenter_id) ON DELETE RESTRICT,
    staff_id TEXT NOT NULL REFERENCES employees(staff_id) ON DELETE RESTRICT,
    work_date TEXT NOT NULL,
    role TEXT NOT NULL,
    required_qualifications TEXT NOT NULL,
    starts_at TEXT NOT NULL,
    ends_at TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('scheduled', 'open', 'filled', 'unresolved')),
    CHECK (julianday(starts_at) < julianday(ends_at)),
    UNIQUE (staff_id, work_date, starts_at, ends_at)
);

CREATE INDEX IF NOT EXISTS shifts_staff_start
    ON shifts(staff_id, starts_at);

CREATE TABLE IF NOT EXISTS coverage_cases (
    case_id TEXT PRIMARY KEY,
    source TEXT NOT NULL CHECK (source IN ('phase1_simulation', 'phase2_retell')),
    source_event_key TEXT NOT NULL,
    provider_call_id TEXT UNIQUE,
    staff_id TEXT REFERENCES employees(staff_id) ON DELETE RESTRICT,
    shift_id TEXT REFERENCES shifts(shift_id) ON DELETE RESTRICT,
    state TEXT NOT NULL CHECK (
        state IN ('verifying', 'needs_review', 'searching', 'offering', 'filled', 'escalated')
    ),
    opened_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    escalation_reason TEXT,
    UNIQUE (source, source_event_key),
    CHECK (state NOT IN ('needs_review', 'escalated') OR escalation_reason IS NOT NULL)
);

CREATE TABLE IF NOT EXISTS call_offs (
    call_off_id TEXT PRIMARY KEY,
    case_id TEXT NOT NULL UNIQUE REFERENCES coverage_cases(case_id) ON DELETE RESTRICT,
    staff_id TEXT NOT NULL REFERENCES employees(staff_id) ON DELETE RESTRICT,
    shift_id TEXT NOT NULL REFERENCES shifts(shift_id) ON DELETE RESTRICT,
    reason_category TEXT,
    confirmed_at TEXT NOT NULL,
    idempotency_key TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS audit_events (
    audit_id TEXT PRIMARY KEY,
    actor_role TEXT NOT NULL CHECK (actor_role IN ('service', 'administrator')),
    action TEXT NOT NULL CHECK (
        action IN ('create', 'read', 'update', 'deactivate', 'authorization_failure')
    ),
    staff_id TEXT REFERENCES employees(staff_id) ON DELETE RESTRICT,
    occurred_at TEXT NOT NULL,
    outcome TEXT NOT NULL CHECK (outcome IN ('success', 'failure'))
);

CREATE INDEX IF NOT EXISTS audit_events_staff_time
    ON audit_events(staff_id, occurred_at);
