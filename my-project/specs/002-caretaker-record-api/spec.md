# Feature Specification: Caretaker Record API

**Feature Branch**: `saishree`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "Create a Python FastAPI REST API backed by SQLite to create, retrieve, update, and delete caretaker records. Retrieve a caretaker by their unique mobile number and use JSON requests and responses."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a Caretaker Record (Priority: P1)

As an authorized administrator, I want to create a caretaker record with valid employee and care-center information, so the system can use the persisted record for approved staffing workflows.

**Why this priority**: Caretaker lookup and staffing workflows depend on accurate employee records in the shared data store.

**Independent Test**: Submit a valid JSON caretaker record for a synthetic employee, then retrieve it by its mobile number and confirm the saved fields match.

**Acceptance Scenarios**:

1. **Given** an authorized administrator submits a valid caretaker record, **When** the record is created, **Then** the response is JSON, includes a stable staff ID, and the record is available from the SQLite-backed service.
2. **Given** a caretaker already has a mobile number, **When** a second create request submits the same number or a different representation that normalizes to the same number, **Then** the request is rejected as a conflict and the existing record is unchanged.
3. **Given** a create request contains missing, malformed, or invalid fields, **When** the request is processed, **Then** the record is not created and the client receives a JSON validation error that does not expose private data.
4. **Given** a request has no mobile number, **When** an otherwise valid caretaker record is created, **Then** it may be saved, but it cannot be retrieved by mobile number until a unique number is assigned.
5. **Given** a create request uses an existing employee code or an unknown care-center ID, **When** the request is processed, **Then** the service rejects it and does not create a partial record.

### User Story 2 - Retrieve a Caretaker by Mobile Number (Priority: P1)

As an authorized service or administrator, I want to retrieve a caretaker using their mobile number, so an approved staffing workflow can obtain the matching employee information without listing the entire roster.

**Why this priority**: Mobile-number lookup is the requested retrieval behavior, and exact matching prevents the wrong employee's information from being returned.

**Independent Test**: Create several synthetic caretaker records with distinct numbers, request one by mobile number, and verify that only the matching caretaker and permitted related scheduling information are returned.

**Acceptance Scenarios**:

1. **Given** exactly one active caretaker has the requested normalized mobile number, **When** an authorized client requests that number, **Then** the response is JSON for that caretaker, including permitted employee fields and associated availability and scheduled-shift information.
2. **Given** no active caretaker has the requested number, **When** an authorized client requests it, **Then** the service returns a JSON not-found error and does not return another employee's information.
3. **Given** the mobile-number query parameter is missing or invalid, **When** the request is processed, **Then** the service returns a JSON validation error without querying a different employee.
4. **Given** a caretaker record is inactive, **When** it is looked up through the active caretaker endpoint, **Then** it is not returned as an active caretaker.
5. **Given** a request has no valid API key or a service key attempts a write operation, **When** access is checked, **Then** the service returns `401` for a missing or invalid key or `403` for insufficient permission, makes no change, and does not disclose whether the caretaker exists.
6. **Given** a lookup succeeds, **When** the request is logged or an error is returned, **Then** the mobile number is not exposed in ordinary logs or error text.

### User Story 3 - Update or Remove a Caretaker (Priority: P2)

As an authorized administrator, I want to update a caretaker's information or remove them from active staffing, so the roster remains accurate while linked shift and audit history remains consistent.

**Why this priority**: Correcting employee information and stopping contact with inactive employees prevents stale or inappropriate use of the roster.

**Independent Test**: Update a synthetic caretaker by stable staff ID, verify the changed data on the next lookup, then deactivate the record and verify it is no longer returned as active.

**Acceptance Scenarios**:

1. **Given** an authorized administrator submits a valid complete update for an existing staff ID, **When** the update succeeds, **Then** the response is JSON and subsequent retrieval reflects the new values.
2. **Given** an update changes a mobile number to one already assigned to another caretaker, **When** the update is processed, **Then** the service returns a JSON conflict and leaves the original record unchanged.
3. **Given** an authorized administrator deletes an existing caretaker, **When** the request succeeds, **Then** the record is deactivated, contact permission is disabled, its mobile number is cleared, and linked shift and audit records remain referentially intact.
4. **Given** a delete request is repeated for a caretaker already deactivated, **When** the request is processed, **Then** it returns a consistent JSON deactivated result without creating duplicate history.
5. **Given** an update or delete references an unknown staff ID, **When** the request is processed, **Then** the service returns a JSON not-found error and changes no data.
6. **Given** the SQLite database is unavailable or a write fails, **When** a create, update, or delete is attempted, **Then** the service returns a JSON failure and does not report success or fall back to temporary in-memory data.

### Edge Cases

- A mobile number is omitted, invalid under the US/NANP numbering plan, or supplied in a different format that normalizes to a number already in use.
- A mobile number is changed while a GET or another update is in progress.
- A caretaker is inactive, lacks a mobile number, or has incomplete role or certification information.
- An employee or care-center foreign key does not exist.
- A malformed JSON body, unsupported field, invalid role/qualification value, or invalid enum value is submitted.
- The SQLite database is unavailable or a write transaction fails; the service must not return success or use an in-memory fallback.
- An API key is missing, invalid, or lacks the access role required for the requested operation.
- A caretaker has linked availability, shifts, cases, or call-offs when an administrator requests deletion.
- Existing data contains duplicate mobile numbers before the uniqueness rule is enabled.

## Requirements *(mandatory)*

### Scope Boundaries

**In scope**:

- A Python FastAPI REST API backed by SQLite for caretaker/employee records.
- JSON request and response bodies for create and update operations, and JSON responses for all operations and errors.
- Caretaker creation, lookup by mobile number, update by stable staff ID, and removal from active staffing.
- Read-only availability and scheduled-shift details in an authorized caretaker lookup.
- Uniqueness, field validation, access control, and preservation of related staffing history.

**Out of scope**:

- An unfiltered endpoint that lists the full caretaker roster.
- Changes to availability, shifts, coverage cases, call-offs, bookings, or transcripts through these caretaker endpoints.
- Production roster import or integration with an existing workforce-management system.
- Defining legal staffing, certification, overtime, or retention policies.
- A public or unauthenticated employee directory.

### Functional Requirements

- **FR-001**: The service MUST expose caretaker operations through a Python FastAPI REST API and MUST use SQLite as the persistent source of caretaker data.
- **FR-002**: The service MUST accept and return JSON for create and update operations and MUST return JSON for every success and error response.
- **FR-003**: `POST /caretaker` MUST create a caretaker from a validated JSON request and return the created record with its stable `staff_id`.
- **FR-004**: `GET /caretaker?staff_mobile_number={number}` MUST require a mobile-number query parameter, validate it as a US/NANP number, and return one matching active caretaker; it MUST NOT return an unfiltered roster. Clients MUST percent-encode a leading `+` as `%2B`.
- **FR-005**: A caretaker lookup response MUST include the permitted Employee fields and associated Availability and scheduled Shift information. It MUST NOT include unrelated employees or CoverageCase, CallOff, transcript, or historical call information by default.
- **FR-006**: `PUT /caretaker/{staff_id}` MUST update the existing caretaker from a complete JSON representation. The stable `staff_id` MUST NOT be changed by the request.
- **FR-007**: `DELETE /caretaker/{staff_id}` MUST remove the caretaker from active staffing by setting `active` to false and `contact_allowed` to false, clearing `staff_mobile_number` from the Employee record, and preserving linked shifts, cases, call-offs, and audit history. It MUST return a JSON result.
- **FR-008**: Every non-null `staff_mobile_number` MUST be validated as a US/NANP number and normalized to E.164 before storage, lookup, and uniqueness checks. It MUST be unique across caretaker records. Duplicate create or update attempts MUST return a conflict and MUST leave stored data unchanged.
- **FR-009**: `employee_code` MUST be unique in the demonstration roster. `carecenter_id` MUST reference the configured demonstration care center.
- **FR-010**: Create and update requests MUST validate required fields (`carecenter_id`, `display_name`, `employee_code`, roles, qualifications, certifications, `active`, and `contact_allowed`), field types, approved allowed values when configured, and foreign-key references before changing persistent data. The allowed-value policy and certification status/expiry representation remain stakeholder decisions; the API MUST NOT invent values or infer certification validity. `staff_mobile_number` and demonstration hour limits may be absent or null where permitted.
- **FR-011**: Availability intervals MUST have a start before the end. Employee and schedule information returned by lookup MUST respect the configured care-center time zone.
- **FR-012**: All operations MUST require an API key in the `X-API-Key` header. Separate least-privilege keys MUST be used: a service key may perform `GET` only, while an administrator key may perform all four operations. Access to mobile numbers, schedules, and certifications MUST follow these permissions. API keys and mobile numbers MUST be redacted from ordinary request logs and error messages.
- **FR-013**: The API MUST return an appropriate JSON result for created, successful, invalid, unauthorized, not-found, conflict, and database-failure outcomes. Error messages MUST NOT expose credentials, database internals, or unnecessary personal information.
- **FR-014**: A repeated delete request for an already inactive caretaker MUST return a consistent deactivated result and MUST NOT duplicate history.
- **FR-015**: The API MUST NOT report a successful create, update, or delete if the corresponding SQLite operation fails.

### API Request and Response Contract

All routes use the `/caretaker` resource and require an `X-API-Key` header. `GET` identifies a caretaker using the `staff_mobile_number` query parameter; it does not use a request body. A leading `+` in the query value MUST be percent-encoded as `%2B`. `PUT` and `DELETE` identify the record by stable `staff_id` so a mobile-number change does not change the resource key.

| Method and route | Required access | Request | Success response |
|---|---|---|---|
| `POST /caretaker` | Administrator key | JSON caretaker fields | `201 Created`, JSON caretaker profile |
| `GET /caretaker?staff_mobile_number={number}` | Service or administrator key | Mobile number in query string; no body | `200 OK`, JSON caretaker profile with permitted availability and shift details |
| `PUT /caretaker/{staff_id}` | Administrator key | Complete JSON representation of mutable caretaker fields | `200 OK`, JSON updated caretaker profile |
| `DELETE /caretaker/{staff_id}` | Administrator key | Staff ID in route; no body | `200 OK`, JSON deactivation result |

Create request example:

```json
{
  "carecenter_id": "demo-carecenter-001",
  "display_name": "Demo Caretaker",
  "employee_code": "DEMO-001",
  "staff_mobile_number": "+12025550101",
  "roles": ["caregiver"],
  "qualifications": [],
  "certifications": [],
  "active": true,
  "contact_allowed": false,
  "weekly_hours_limit": null,
  "overtime_limit": null
}
```

Caretaker response example:

```json
{
  "caretaker": {
    "staff_id": "demo-staff-001",
    "carecenter_id": "demo-carecenter-001",
    "display_name": "Demo Caretaker",
    "employee_code": "DEMO-001",
    "staff_mobile_number": "+12025550101",
    "roles": ["caregiver"],
    "qualifications": [],
    "certifications": [],
    "active": true,
    "contact_allowed": false,
    "weekly_hours_limit": null,
    "overtime_limit": null
  },
  "availability": [],
  "shifts": []
}
```

The mobile number in a response is available only to an authorized client whose access permits it. The example number, employee data, and role/certification values are fictional and do not establish approved vocabularies or certification validity; null limits are not approved staffing policy.

Successful delete response example:

```json
{
  "staff_id": "demo-staff-001",
  "status": "deactivated",
  "active": false,
  "contact_allowed": false
}
```

Validation and error responses use this JSON envelope:

```json
{
  "error": {
    "code": "duplicate_mobile_number",
    "message": "A caretaker with this mobile number already exists."
  }
}
```

Use `201` for creation, `200` for successful read/update/deactivation, `400` for malformed JSON, `401` for a missing or invalid API key, `403` for an API key without permission, `404` for an unknown active caretaker, `409` for uniqueness conflicts, `422` for invalid fields, `500` for an unexpected server failure, and `503` when SQLite is unavailable. No error response may echo the submitted phone number, API key, or internal database details.

### Key Entities and SQLite Data Model

This feature uses the following SQLite-backed records. The API creates and updates Employee records; it reads associated Availability and Shift data for lookup. CoverageCase and CallOff records remain owned by the coverage workflow.

#### Carecenter

One configured demonstration location.

| Field | Meaning and validation |
|---|---|
| `carecenter_id` | Stable primary key. |
| `display_name` | Fictional/demo label. |
| `timezone` | Valid IANA time-zone name used to interpret shift dates and contact windows. |

#### Employee

Fictional care staff, or an explicitly consented test participant for controlled calls.

| Field | Meaning and validation |
|---|---|
| `staff_id` | Stable primary key assigned on create; not a real employee identifier. |
| `carecenter_id` | Foreign key to the demonstration Carecenter. |
| `display_name` | Synthetic or explicitly approved test name. |
| `employee_code` | Synthetic verification identifier; unique in the demo roster. |
| `staff_mobile_number` | Optional; synthetic by default, validated as US/NANP, stored in E.164 form, and unique when present. Available only to authorized call operations and excluded from ordinary dashboard responses. |
| `roles`, `qualifications`, `certifications` | Demo role, training/qualification set, and certification information. Allowed-value policy and whether certification entries include status or expiry remain unresolved; the API does not infer eligibility or validity. |
| `active`, `contact_allowed` | Hard eligibility flags; both must be true before an offer. |
| `weekly_hours_limit`, `overtime_limit` | Demonstration values only; not legal or operational policy. |

#### Availability

Availability periods associated with an employee.

| Field | Meaning and validation |
|---|---|
| `availability_id` | Stable primary key. |
| `staff_id` | Foreign key to Employee. |
| `starts_at`, `ends_at` | ISO 8601 instants; start MUST be before end. |
| `available` | Explicit opt-in status for the interval. |

#### Shift

One synthetic shift assignment for an employee on a particular day; separate shifts on the same date use separate rows.

| Field | Meaning and validation |
|---|---|
| `shift_id` | Stable primary key. |
| `carecenter_id` | Foreign key to Carecenter. |
| `staff_id` | Foreign key to Employee originally assigned to the shift. |
| `work_date` | Care-center-local date on which the shift starts. |
| `role`, `required_qualifications` | Requirements a replacement candidate must satisfy. |
| `starts_at`, `ends_at` | ISO 8601 instants with start before end; display in the care-center time zone. Overnight shifts may end on the following local date. |
| `status` | One of `scheduled`, `open`, `filled`, or `unresolved`. |

Prevent duplicate daily assignments with uniqueness on (`staff_id`, `work_date`, `starts_at`, `ends_at`). For overnight shifts, `work_date` is the local date on which the shift starts.

#### CoverageCase

Tracks one inbound call-off interaction or Phase 1 simulation, including cases where verification fails before a CallOff can be recorded.

| Field | Meaning and validation |
|---|---|
| `case_id` | Stable primary key. |
| `source` | `phase1_simulation` or `phase2_retell`. |
| `source_event_key` | Unique per source interaction; used to deduplicate retries. |
| `provider_call_id` | Nullable Retell call ID; unique when present. |
| `staff_id`, `shift_id` | Nullable until the caller is verified and the shift is confirmed. |
| `state` | One of `verifying`, `needs_review`, `searching`, `offering`, `filled`, or `escalated`. |
| `opened_at`, `updated_at` | UTC timestamps. |
| `escalation_reason` | Required when state is `needs_review` or `escalated`. |

#### CallOff

The confirmed absence. Create it only after employee verification, shift read-back, and explicit confirmation.

| Field | Meaning and validation |
|---|---|
| `call_off_id` | Stable primary key. |
| `case_id` | Unique foreign key to CoverageCase. |
| `staff_id`, `shift_id` | Required foreign keys matching the verified case and employee originally assigned to the shift. |
| `reason_category` | Optional controlled category; do not retain free-form sensitive detail. |
| `confirmed_at` | UTC timestamp of confirmation. |
| `idempotency_key` | Unique per confirmed call-off operation. |

### Success Criteria *(mandatory)*

#### Measurable Outcomes

- **SC-001**: 100% of valid synthetic caretaker-create requests produce one retrievable profile with the assigned stable staff ID.
- **SC-002**: 100% of valid mobile-number lookups return only the active caretaker whose normalized number matches the request.
- **SC-003**: In all duplicate-number create and update tests, the conflicting operation is rejected and the previously stored caretaker data remains unchanged.
- **SC-004**: In all update and deactivation tests, updated profile values appear on subsequent lookups, deactivated caretakers are no longer found by their former mobile number, and linked shift and audit references remain intact.
- **SC-005**: In all invalid, unauthorized, not-found, and conflict test cases, the request is rejected without changing existing caretaker data or exposing private contact information.
- **SC-006**: An authorized lookup returns the permitted employee profile, availability, and shift details, and returns no unrelated caretaker or call-history data.

## Assumptions

- `caretaker` is the API resource name for the existing Employee record; it does not create a separate employee identity.
- The API uses `carecenter_id` as the stable identifier for the one configured demonstration Carecenter. Other features must use the same location identity rather than creating a duplicate Carecenter.
- US/NANP mobile numbers are normalized to E.164 before storage, lookup, and uniqueness checks.
- Separate API keys enforce the access roles in the API contract: service keys are read-only and administrator keys can manage caretaker records. Key provisioning, rotation, and protected storage must follow approved deployment controls.
- Mobile numbers remain optional in the Employee record. A caretaker without a mobile number cannot be retrieved through the mobile lookup route.
- GET returns an active Employee profile and its related availability and scheduled-shift information. It does not return CoverageCase, CallOff, transcript, or historical call records by default.
- PUT replaces the complete mutable caretaker representation. `staff_id` remains stable and immutable.
- DELETE is logical deactivation: it disables the employee for contact and staffing, clears the mobile number from the Employee record, and preserves linked records using the stable `staff_id` for audit and retention. The API does not physically erase the history.
- Any direct mobile-number access is limited to authenticated, authorized service clients; logging and dashboard responses do not expose the number without permission.
- Synthetic employee and schedule records are used by default. Controlled phone testing requires explicit consent and authorization.
- Overtime limits, weekly-hour limits, qualification rules, and certification policies remain demonstration or stakeholder-approved values and are not inferred by this API.

## Clarifications

### Resolved on 2026-12-23

- **Authentication**: Require an API key in the `X-API-Key` header.
- **API-key permissions**: Use separate least-privilege keys. Service keys may use `GET` only; administrator keys may use `GET`, `POST`, `PUT`, and `DELETE`.
- **Mobile-number normalization**: Validate US/NANP numbers and normalize them to E.164.

### Pending stakeholder decisions

- Define the approved allowed-value policy and values for roles, qualifications, and certifications.
- Define whether certification records include status and/or expiration data. The current string-array examples are provisional and do not demonstrate certification validity.
- Confirm the Carecenter timezone, audit-retention policy, and API-key provisioning/rotation controls before deployment.
