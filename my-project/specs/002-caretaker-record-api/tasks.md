# Tasks: Caretaker Record API

**Input**: Design documents from `specs/002-caretaker-record-api/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/openapi.json`

**Tests**: Required by the project constitution and feature success criteria. Write each focused test before its implementation and confirm that it fails for the missing behavior.

## Phase 1: Setup

**Purpose**: Initialize the Python service and test layout.

- [x] T001 [P] Create the package and test directories from `plan.md` under `src/shiftsaver_voice_api/` and `tests/{unit,integration,contract,e2e}/`.
- [x] T002 [P] Confirm the proposed Python 3.12 runtime during project setup and add `pyproject.toml` with FastAPI, Pydantic, Uvicorn, `phonenumbers`, and pytest/test-client dependencies.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish configuration, persistence, authentication, validation, and privacy controls shared by all user stories.

- [ ] T003 Confirm the role/qualification value policy and certification record shape with stakeholders; record the decision in `spec.md` and `data-model.md`. Until resolved, use only the documented provisional string-array representation for synthetic CRUD data and do not treat it as proof of eligibility or certification validity. Confirm the Carecenter timezone, audit retention, and API-key provisioning/rotation/revocation controls before deployment.
- [x] T004 [P] Write settings and API-key authorization tests in `tests/unit/test_settings.py` and `tests/unit/test_security.py`, covering missing configuration, invalid keys, service read-only permissions, and administrator permissions.
- [x] T005 [P] Write phone normalization tests in `tests/unit/test_phone_numbers.py` for valid US/NANP national and E.164 input, canonical E.164 output, invalid numbers, and values that must not be interpreted as a different region.
- [x] T006 [P] Write SQLite schema tests in `tests/integration/test_database_schema.py` for foreign keys, unique employee codes and non-null mobile numbers, nullable mobile numbers, and transaction rollback.
- [x] T007 [P] Write request-schema and audit-redaction tests in `tests/unit/test_caretaker_schemas.py` and `tests/unit/test_audit.py`, including rejection of unsupported fields and exclusion of phone numbers and keys from audit/log payloads.
- [x] T008 Implement typed runtime configuration in `src/shiftsaver_voice_api/config.py` for the SQLite path, Carecenter identity/timezone, and distinct service and administrator keys; fail closed when required settings are absent or the keys are not distinct.
- [x] T009 Implement `src/shiftsaver_voice_api/database/migrations/001_initial.sql` and `src/shiftsaver_voice_api/database/connection.py` for the shared Carecenter, Employee, Availability, Shift, CoverageCase, CallOff, and audit records; enforce foreign keys and unique constraints, owner-only database file permissions, and explicit transaction handling.
- [x] T010 Implement API-key dependencies in `src/shiftsaver_voice_api/security/dependencies.py`; permit service keys to use GET only and administrator keys to use all four operations.
- [x] T011 Implement US/NANP validation and E.164 normalization in `src/shiftsaver_voice_api/services/phone_numbers.py`; use the same normalizer for create, update, and lookup.
- [x] T012 Implement Pydantic request and response schemas in `src/shiftsaver_voice_api/schemas/caretaker.py`, keeping certification data provisional until T003 resolves its final shape.
- [x] T013 Implement JSON error handling and redacted logging in `src/shiftsaver_voice_api/main.py`, and append-only audit recording in `src/shiftsaver_voice_api/audit.py`; never record API keys, phone numbers, request-body copies, or transcripts.

**Checkpoint**: Shared infrastructure is ready. Production use remains gated on the stakeholder decisions in T003.

---

## Phase 3: User Story 1 - Create a Caretaker Record (Priority: P1)

**Goal**: An administrator creates a validated synthetic caretaker record with a stable ID and no duplicate employee code or normalized mobile number.

**Independent Test**: Submit a valid JSON record with an administrator key, then retrieve it by its US/NANP mobile number and verify the stored profile and stable ID.

### Tests for User Story 1

- [x] T014 [P] [US1] Write POST contract tests in `tests/contract/test_caretaker_create.py` for successful JSON creation, administrator-only access, missing/invalid keys, invalid input, unknown Carecenter, and JSON error responses.
- [x] T015 [P] [US1] Write create integration tests in `tests/integration/test_caretaker_create.py` for employee-code conflicts, equivalent phone formats normalizing to the same E.164 value, concurrent duplicate creates, and rollback without partial records.

### Implementation for User Story 1

- [x] T016 [US1] Implement caretaker persistence and database-conflict mapping in `src/shiftsaver_voice_api/repositories/caretakers.py`; the service owns the transaction so employee and audit writes commit atomically.
- [x] T017 [US1] Implement create validation and audit orchestration in `src/shiftsaver_voice_api/services/caretakers.py`, using the shared phone normalizer and only approved value rules.
- [x] T018 [US1] Implement `POST /caretaker` in `src/shiftsaver_voice_api/api/caretakers.py`; require an administrator key and return `201` with the JSON caretaker profile.

**Checkpoint**: The create story passes its contract and SQLite integration tests independently.

---

## Phase 4: User Story 2 - Retrieve a Caretaker by Mobile Number (Priority: P1)

**Goal**: A service or administrator retrieves exactly one active caretaker by normalized mobile number, with only permitted availability and shift details.

**Independent Test**: Seed multiple synthetic records and related schedules, request one with an encoded US E.164 number, and verify that only the matching active caretaker and permitted related data are returned.

### Tests for User Story 2

- [x] T019 [P] [US2] Write GET contract tests in `tests/contract/test_caretaker_lookup.py` for service/admin access, encoded `%2B` query values, invalid input, no match, inactive records, and JSON errors.
- [x] T020 [P] [US2] Write lookup integration tests in `tests/integration/test_caretaker_lookup.py` for matching after normalization, associated availability and scheduled shifts, and exclusion of unrelated employees, cases, call-offs, transcripts, and history.

### Implementation for User Story 2

- [x] T021 [US2] Implement active-caretaker lookup and related availability/shift reads in `src/shiftsaver_voice_api/repositories/caretakers.py`, scoped to the matched `staff_id`.
- [x] T022 [US2] Implement lookup normalization, response filtering, and access audit orchestration in `src/shiftsaver_voice_api/services/caretakers.py`.
- [x] T023 [US2] Implement `GET /caretaker` in `src/shiftsaver_voice_api/api/caretakers.py`; require `staff_mobile_number`, accept service or administrator keys, and return only the matching active profile.

**Checkpoint**: The lookup story passes independently and does not expose data outside the authorized caretaker profile.

---

## Phase 5: User Story 3 - Update or Remove a Caretaker (Priority: P2)

**Goal**: An administrator updates a caretaker by stable `staff_id` or deactivates the record without deleting linked history.

**Independent Test**: Update a seeded record, verify subsequent lookup, deactivate it, repeat the delete, and verify its old mobile number no longer returns an active record while linked references remain intact.

### Tests for User Story 3

- [x] T024 [P] [US3] Write PUT/DELETE contract tests in `tests/contract/test_caretaker_admin.py` for administrator-only access, stable IDs, complete updates, duplicate-number conflicts, not-found results, repeated deactivation, and JSON responses.
- [x] T025 [P] [US3] Write update/deactivation integration tests in `tests/integration/test_caretaker_admin.py` for atomic updates, uniqueness races, retained foreign-key history, one audit outcome per deactivation, and failed-write rollback.

### Implementation for User Story 3

- [x] T026 [US3] Implement transactional profile replacement and logical deactivation in `src/shiftsaver_voice_api/repositories/caretakers.py`; clear the number and disable contact on deactivation while preserving linked records.
- [x] T027 [US3] Implement update validation, repeat-delete behavior, and audit outcomes in `src/shiftsaver_voice_api/services/caretakers.py`.
- [x] T028 [US3] Implement `PUT /caretaker/{staff_id}` and `DELETE /caretaker/{staff_id}` in `src/shiftsaver_voice_api/api/caretakers.py`; require an administrator key and return the specified JSON results.

**Checkpoint**: All CRUD operations pass independently, preserve linked history, and enforce the service/admin access split.

---

## Phase 6: Polish and Cross-Cutting Validation

**Purpose**: Verify the complete API and keep operational instructions aligned with the implementation.

- [ ] T029 [P] Add end-to-end API tests in `tests/e2e/test_caretaker_workflow.py` for create → lookup → update → deactivate using a temporary SQLite database and separate service/admin keys.
- [ ] T030 [P] Add contract conformance checks in `tests/contract/test_openapi.py` for the routes, `X-API-Key` header, key permissions, JSON schemas, and documented status codes in `specs/002-caretaker-record-api/contracts/openapi.json`.
- [ ] T031 Verify phone-number and API-key redaction in actual application/access logs and confirm unauthenticated or underprivileged requests reveal no caretaker existence.
- [ ] T032 Update `specs/002-caretaker-record-api/quickstart.md` to match the implemented configuration and commands, then execute its local setup and test steps with synthetic data only.
- [ ] T033 Verify deployment remains disabled until T003's Carecenter timezone, audit-retention, unresolved value/certification decisions, and API-key lifecycle controls are approved; require HTTPS and keep SQLite accessible only to the API host.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 and T002 can start immediately.
- **Foundational (Phase 2)**: Depends on setup and provides the shared configuration, database, authentication, normalization, schema, audit, and error handling required by all user stories.
- **User Stories (Phases 3–5)**: Depend on the technical foundation. T003's unresolved stakeholder decisions remain a production gate; provisional synthetic CRUD work must not infer qualification or certification validity.
- **Polish (Phase 6)**: Depends on all three user stories.

### User Story Dependencies

- **US1 (P1)**: Can be implemented after the foundation; does not depend on another user story.
- **US2 (P1)**: Can be tested independently with database fixtures; its implementation reuses the repository, service, and route modules from US1.
- **US3 (P2)**: Can be tested independently with database fixtures; its implementation extends the same repository, service, and route modules.
- Implement stories sequentially in priority order to avoid conflicting edits to shared modules, while keeping their tests and acceptance criteria independently runnable.

### Within Each User Story

- Write and run the focused tests first; confirm they fail for the missing behavior.
- Implement repository operations before service orchestration and route handlers.
- Complete each story's contract and persistence tests before proceeding to the next story.

---

## Implementation Strategy

### MVP First

1. Complete project setup and shared infrastructure.
2. Complete US1 create and verify it independently.
3. Complete US2 lookup and verify that API-key permissions and response filtering hold.
4. Complete US3 update/deactivation and verify history preservation.
5. Run the end-to-end workflow and quickstart checks. Do not enable production use while stakeholder gates remain open.

### Notes

- `[P]` tasks touch separate files and may run in parallel when their listed prerequisites are met.
- Story labels map tasks to the corresponding user story in `spec.md`.
- Use synthetic records for tests; do not use production employee data.
- API keys and phone numbers must not appear in ordinary logs, audit payloads, or error messages.
- Do not add roster-list, call-off, shift-booking, eligibility, or certification-validity behavior to this caretaker API.
