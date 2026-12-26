# Implementation Plan: Caretaker Record API

**Branch**: `saishree` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

## Summary

Build an API-key-authenticated Python FastAPI service backed by SQLite for creating, looking up, updating, and deactivating caretaker (Employee) records. Separate least-privilege keys allow service clients to look up caretakers and administrators to manage records. US/NANP mobile numbers are normalized to E.164. Database constraints and transactions protect uniqueness and preserve linked history.

## Technical Context

**Language/Version**: Python 3.12.

**Primary Dependencies**: FastAPI, Pydantic, Uvicorn, and `phonenumbers`; Python standard-library `sqlite3` for persistence. Pytest and FastAPI's test client for tests.

**Storage**: SQLite file on the API host's persistent storage. Carecenter and employee data use the shared `carecenter_id` identity from feature 001.

**Testing**: Pytest unit, SQLite integration, API contract, and concurrency tests; no live telephony is part of this feature.

**Target Platform**: Local development and Linux deployment. For the PoC deployment, align with the AWS EC2 Ubuntu recommendation in feature 001; the dashboard accesses the API over HTTPS, never the SQLite file directly.

**Project Type**: Single Python web service.

**Performance Goals**: No numeric latency or throughput target is specified. Measure the PoC before proposing a target.

**Constraints**: Every operation requires an `X-API-Key`; service keys are read-only and administrator keys may use all operations. US/NANP numbers are normalized to E.164. Allowed role/qualification values and certification status/expiry shape remain stakeholder decisions. Use synthetic records; do not expose API keys or phone numbers in ordinary logs or errors. SQLite writes must use constraints and transactions; failed database operations must not return success.

**Scale/Scope**: One configured demonstration Carecenter; no roster-list endpoint. Record-volume and concurrency targets are not specified.

## Constitution Check

- **Voice-first interaction — Pass**: This API is a backend capability. It adds no employee-facing app, portal, chat, or keypad workflow; voice interactions remain in the voice layer.
- **Deterministic decisions — Pass**: The API validates and returns caretaker data only. Eligibility, certification decisions, ranking, and bookings remain deterministic backend responsibilities and are not delegated to a language model.
- **Transactional integrity — Pass**: Unique constraints, explicit write transactions, stable identifiers, and logical deactivation protect record consistency. This feature does not book shifts.
- **Escalation and auditability — Pass with integration condition**: Coverage escalation remains owned by feature 001. Sensitive record access and mutations must be auditable without recording phone numbers or credentials; retention follows approved policy.
- **Architecture, privacy, and tests — Pass with implementation gates**: FastAPI owns API/business orchestration, SQLite owns persistence, and the dashboard uses the API over HTTPS. Separate API keys enforce the service/admin access split. Tests cover authorization, validation, uniqueness races, transaction failures, and data disclosure boundaries.

**Pre-implementation gates**: Configure and protect the separate API keys; confirm the allowed-value policy and certification record shape; supply the Carecenter timezone; approve audit-retention and key rotation/revocation controls. The API must not treat unapproved role or certification values as eligible.

## Project Structure

### Documentation (this feature)

```text
specs/002-caretaker-record-api/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── openapi.json
```

### Source Code (project root)

```text
src/shiftsaver_voice_api/
├── main.py
├── config.py
├── errors.py
├── api/
│   └── caretakers.py
├── schemas/
│   └── caretaker.py
├── services/
│   ├── caretakers.py
│   └── phone_numbers.py
├── repositories/
│   └── caretakers.py
├── database/
│   ├── connection.py
│   └── migrations/
│       └── 001_initial.sql
├── security/
│   └── dependencies.py
└── audit.py

tests/
├── unit/
├── integration/
├── contract/
└── e2e/
```

**Structure Decision**: Use one Python service with thin FastAPI routes, request/response schemas, a caretaker service for validation and transaction orchestration, and a SQLite repository. Keep authentication and audit dependencies explicit so they can be replaced/configured without weakening route protection. Keep the initial schema migration alongside the service; share the Carecenter identity and SQLite database with feature 001 rather than creating a second location model.
