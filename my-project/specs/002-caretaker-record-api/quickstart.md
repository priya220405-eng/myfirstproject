# Quickstart: Caretaker Record API

**Feature**: [spec.md](./spec.md)
**Plan**: [plan.md](./plan.md)

## Current implementation scope

The API implements create, lookup, update, and deactivation backed by a
persistent SQLite database.

Use synthetic employee data only. This feature does not make eligibility,
qualification, certification-validity, or staffing-policy decisions. Production
use remains blocked until the open stakeholder decisions in task T003 are
approved.

## Prerequisites

- Python 3.12.
- `uv` for dependency management.
- Separate service and administrator API keys, kept outside source control.
- An explicitly configured Carecenter ID and IANA timezone. `UTC` below is a
  local demonstration value, not an operational Carecenter policy.

## Local setup

```bash
cd my-project
uv sync --extra dev
```

Configure a persistent database path, synthetic Carecenter identity, and
distinct test keys in the local shell. For example, generate test-only keys
without printing them:

```bash
export CARETAKER_DATABASE_PATH="$PWD/data/caretaker.sqlite3"
export CARETAKER_CARECENTER_ID="demo-carecenter-001"
export CARETAKER_CARECENTER_DISPLAY_NAME="Demo Carecenter"
export CARETAKER_CARECENTER_TIMEZONE="UTC"
export CARETAKER_SERVICE_API_KEY="$(openssl rand -hex 32)"
export CARETAKER_ADMIN_API_KEY="$(openssl rand -hex 32)"
```

The service creates the schema and the configured Carecenter on startup. It
fails closed if required configuration is missing, the keys are identical, the
timezone is invalid, or the existing Carecenter differs from the configured
identity. The SQLite file is restricted to owner-only permissions. Do not set
`CARETAKER_DATABASE_PATH` to an in-memory database.

Start the API on loopback with access logging disabled so future lookup query
parameters cannot appear in standard request logs:

```bash
uv run uvicorn shiftsaver_voice_api.main:app --reload --host 127.0.0.1 --no-access-log
```

## Create a synthetic caretaker

Every request requires `X-API-Key`. The service key is read-only; record
creation requires the administrator key.

```bash
curl --fail-with-body \
  -H "X-API-Key: $CARETAKER_ADMIN_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "carecenter_id": "demo-carecenter-001",
    "display_name": "Demo Caretaker",
    "employee_code": "DEMO-001",
    "staff_mobile_number": "+12025550101",
    "roles": ["caregiver"],
    "qualifications": [],
    "certifications": [],
    "active": true,
    "contact_allowed": false
  }' \
  http://127.0.0.1:8000/caretaker
```

The number is normalized to US E.164 before storage. The response is JSON with
the stable `staff_id`, caretaker profile, and empty availability and shift
collections. Duplicate employee codes and normalized mobile numbers return
`409`; malformed input and unknown Carecenters return JSON errors without
echoing private input.

## Look up a caretaker

Service and administrator keys may look up one active caretaker by mobile
number. Encode a leading `+` as `%2B`; `--data-urlencode` handles this for curl:

```bash
curl --get \
  --data-urlencode "staff_mobile_number=+12025550101" \
  -H "X-API-Key: $CARETAKER_SERVICE_API_KEY" \
  http://127.0.0.1:8000/caretaker
```

The JSON response contains only the matched caretaker, that caretaker's
availability, and scheduled shifts. Schedule instants are displayed using the
configured Carecenter timezone. It does not include coverage cases, call-offs,
transcripts, or unrelated employees. An invalid number returns `422`; a missing
or inactive match returns `404`.

## Update a caretaker

Updates require the administrator key and replace the complete profile. Use the
stable `staff_id` from the create or lookup response:

```bash
curl --fail-with-body \
  -X PUT \
  -H "X-API-Key: $CARETAKER_ADMIN_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "carecenter_id": "demo-carecenter-001",
    "display_name": "Updated Demo Caretaker",
    "employee_code": "DEMO-001",
    "staff_mobile_number": "+12025550101",
    "roles": ["caregiver"],
    "qualifications": [],
    "certifications": [],
    "active": true,
    "contact_allowed": false
  }' \
  http://127.0.0.1:8000/caretaker/STAFF_ID
```

Include every profile field in the request. The `staff_id` is assigned by the
server and cannot be changed. Duplicate employee codes or normalized mobile
numbers return `409`.

## Deactivate a caretaker

Deactivation also requires the administrator key. It is logical, not a hard
delete: the record remains for linked schedule and call history, while its
mobile number is cleared and contact is disabled. Repeating the request returns
the same successful result without creating another deactivation audit event.

```bash
curl --fail-with-body \
  -X DELETE \
  -H "X-API-Key: $CARETAKER_ADMIN_API_KEY" \
  http://127.0.0.1:8000/caretaker/STAFF_ID
```

The response reports `status: "deactivated"`, `active: false`, and
`contact_allowed: false`. An unknown `staff_id` returns `404`.

## Tests

Run the unit, contract, and SQLite integration tests with synthetic data:

```bash
uv run --no-sync pytest
```

No live telephony is used. Do not expose the API publicly until HTTPS, key
provisioning/rotation/revocation, Carecenter timezone, audit retention, and
role/qualification/certification policies have been approved.
