# Research: Caretaker Record API

**Feature**: [spec.md](./spec.md)
**Plan**: [plan.md](./plan.md)

## Decisions

| Topic | Decision for the plan | Rationale |
|---|---|---|
| API framework | Python FastAPI with Pydantic request/response schemas | Directly required by the feature; provides typed JSON validation and an explicit route boundary. |
| Python runtime | Python 3.12 | The user confirmed the plan's proposed runtime during project setup. |
| SQLite access | Use Python's standard-library `sqlite3` behind a small repository layer; do not add an ORM for this PoC without a demonstrated need. | Keeps the dependency surface small while allowing explicit foreign-key enforcement and transaction boundaries. |
| Shared location identity | Use the Carecenter entity and `carecenter_id` used by feature 001. | Prevents separate location identities or incompatible foreign keys between features. |
| Mobile-number uniqueness | Normalize before persistence and lookup, then enforce uniqueness in SQLite on the stored normalized value; allow multiple `NULL` values. | Application validation gives useful errors; the database constraint remains authoritative under concurrent requests. |
| Normalization policy | Validate US/NANP numbers and normalize to E.164 for storage, lookup, and uniqueness checks. | The user selected the US/NANP rule; equivalent national and international representations must resolve to one canonical value. |
| Normalization implementation | Use the `phonenumbers` Python package with the US region and E.164 formatting; percent-encode a leading `+` in the GET query string. | Provides one consistent parser/formatter for create, update, and lookup without ad hoc string manipulation. |
| Update and delete identity | Update and deactivate by stable `staff_id`; never use the mobile number as the mutation key. | A phone-number change must not change the resource identity. |
| Delete semantics | Logical deactivation in one transaction: set `active` and `contact_allowed` false and clear the mobile number; preserve linked rows. | Required by the specification and keeps case, shift, call-off, and audit references intact. |
| Lookup response | Return one active caretaker plus that employee's permitted availability and scheduled shifts; do not include cases, call-offs, transcripts, or another employee's data. | Matches the required response boundary and minimizes unnecessary sensitive data. |
| Authorization | Require an `X-API-Key` on all routes and use separate least-privilege keys: service keys may use GET only; administrator keys may use all four routes. | The user selected API-key authentication and the separate service/admin permission split. Keys must not be committed or logged. |
| Role, qualification, and certification values | Keep the allowed-value policy and exact vocabularies open for stakeholder decision. Do not invent lists or infer qualification validity. | The user left this decision unresolved. |
| Certification record shape | Keep status/expiration representation open. The existing string-array examples are provisional and cannot establish certification validity. | The user left this decision unresolved. |
| Audit and logging | Audit sensitive access and record mutations using actor, action, target staff ID, timestamp, and outcome. Redact phone numbers, credentials, request bodies, and sensitive query values from ordinary logs and audit payloads. | Supports authorized access review without duplicating or leaking protected values. Retention remains policy-controlled. |
| Test boundary | Use temporary SQLite databases and explicit US/NANP test fixtures; override authentication only in tests. | Enables deterministic validation without making test settings implicit production defaults. |

## Open Decisions and Gates

These are stakeholder decisions, not inferred implementation defaults:

1. **Allowed record values**: Decide whether roles, qualifications, and certifications use stakeholder-configured catalogs or another validation policy, and approve the exact vocabularies. Do not enable production writes against invented values.
2. **Certification record shape**: Decide whether certifications are codes only or include status and/or expiration. Until resolved, do not interpret the current string-array representation as valid/current certification.
3. **Carecenter configuration**: Supply the configured Carecenter ID and IANA timezone for a real test location. `UTC` is acceptable only as an explicit test fixture, not an assumed operational timezone.
4. **API-key operations**: Approve key provisioning, protected storage, rotation, and revocation controls before deployment.
5. **Audit retention and access**: Approve retention and identify which authorized actors may retrieve mobile numbers, schedules, and certifications.

## Deferred Research

No external identity provider or production-workforce integration is selected by the specification. Revisit those choices only if an approved requirement adds such an integration.
