<!--
Sync Impact Report
- Version change: none (new constitution) -> 1.0.0
- Principles added: Voice-First Interaction; Deterministic Eligibility and Staffing-Rule Enforcement;
  Idempotent and Transactional Shift Integrity; Human Escalation and Auditability;
  Maintainable Architecture and Test-Driven Reliability
- Sections added: Additional Constraints; Development Workflow
- Sections removed: none
- Follow-up TODO: Confirm the original ratification date.
-->

# ShiftSaver Voice Constitution

## Core Principles

### I. Voice-First Interaction
Employees MUST be able to report call-offs and receive replacement-shift offers through ordinary spoken telephone calls. Core employee workflows MUST NOT depend on a mobile application, portal, chat interface, or keypad input. Voice prompts MUST identify the system as automated, confirm critical shift details, request explicit acceptance or decline, and avoid disclosing private information before verification. The voice workflow MUST stop or hand off when speech or identity is too uncertain to proceed safely.

### II. Deterministic Eligibility and Staffing-Rule Enforcement
Python/FastAPI MUST make and enforce identity-verification, role and certification qualification, availability, shift-conflict, minimum-rest, overtime, candidate-ranking, and booking decisions. The language model MUST NOT independently determine or override any of these decisions. Every candidate MUST pass all applicable approved hard filters before an offer; ranking MUST be deterministic, explainable, and applied only after those filters. Eligibility MUST be revalidated immediately before booking. Certification rules, staffing thresholds, contact windows, and ranking weights not approved in project policy MUST remain stakeholder-configurable; implementations MUST NOT invent values or treat an unapproved default as policy.

### III. Idempotent and Transactional Shift Integrity
Call-off recording and shift booking MUST use idempotency keys and persistent unique identifiers so retries and duplicate webhooks do not create duplicate records. Booking MUST be atomic or use an equivalent transactional compare-and-set/locking mechanism. Concurrent acceptances MUST result in no more than one booking for a shift, and a candidate who loses that race MUST be told the shift is no longer available. The system MUST recheck current eligibility and schedule conflicts at booking time and stop further outreach once a booking succeeds.

### IV. Human Escalation and Auditability
The system MUST escalate unresolved coverage shortages, candidate exhaustion, reached cutoffs, failed or uncertain verification, and critical processing errors to an authorized supervisor or staffing coordinator. It MUST NOT report a shift as filled until booking success is confirmed. The audit trail MUST associate each call-off with a unique event and timestamp and record verification outcomes, eligibility decisions and exclusion reasons, ranking reasons, each outbound attempt and disposition, booking outcomes, and escalations. Audit records and transcripts MUST be access-controlled and retained only according to approved retention policy.

### V. Maintainable Architecture and Test-Driven Reliability
Responsibilities MUST remain separated: Retell AI handles voice interaction and event delivery; Python/FastAPI handles verification and business rules; the data store persists staff, certification, schedule, call, booking, and audit state; Streamlit provides the authorized operational dashboard. No layer may make decisions assigned to another layer by this contract. Behavior changes MUST be preceded by focused tests and MUST pass applicable unit, integration, and end-to-end tests before acceptance. The test suite MUST cover eligibility and certification filters, rest and overtime boundaries using approved policy values, duplicate requests and webhooks, concurrent booking attempts, supervisor escalation, and voice workflows including acceptance, decline, no-answer, voicemail, and handoff.

## Additional Constraints

- The MVP MUST use synthetic staff and schedule data for development and demonstrations. Real employee or resident data MUST NOT be used without authorization; unnecessary resident data MUST NOT be collected.
- Employee phone numbers, schedules, certifications, and call transcripts MUST be protected with authenticated access, least privilege, and encrypted transport. Credentials MUST be protected and MUST NOT be committed to source control.
- The Streamlit dashboard MUST be limited to authorized supervisors and administrators. Access to employee information MUST be restricted to the minimum needed for each role.
- Transcript redaction, retention periods, identity factors, certification requirements, calling windows, overtime limits, minimum rest periods, and other staffing policies MUST follow stakeholder-approved configuration. If approval or a required value is missing, the system MUST fail safely or escalate rather than silently treating a guessed value as approved.
- Webhook handlers MUST authenticate and validate incoming events, enforce replay protection, deduplicate events, and reconcile duplicate or out-of-order delivery against persisted state.
- The MVP MUST NOT perform payroll processing, agency staffing procurement, automated overtime approval, automated discipline or attendance adjudication, clinical decisions, resident-care recommendations, or automated legal/regulatory eligibility determinations.
- Applicable recording-consent, automated-dialing, employment, healthcare privacy, and data-protection requirements MUST be reviewed and approved by the organization before a pilot.

## Development Workflow

- Each implementation change MUST trace to an approved requirement or explicitly identify the stakeholder decision it needs. Unapproved policy values MUST be recorded as open decisions, not inferred.
- Tests MUST exercise observable outcomes and failure cases. Integration tests MUST validate API, persistence, authentication, webhook, and transaction boundaries; end-to-end tests MUST cover call-off through resolution or escalation.
- Concurrent booking tests MUST demonstrate that simultaneous acceptances cannot produce duplicate coverage. Duplicate call-off and webhook tests MUST demonstrate idempotent results.
- Changes MUST preserve the defined architecture boundaries, access controls, and audit requirements. Any proposed deviation requires documented rationale and stakeholder review before implementation.
- Before acceptance, the author MUST run the relevant tests and report failures explicitly. A feature MUST NOT be considered complete if required tests are absent or failing.

## Governance

This constitution governs project specifications, plans, implementation, tests, and reviews. When a change conflicts with a principle, the conflict MUST be resolved before implementation or acceptance; operational convenience does not authorize bypassing identity, certification, staffing, privacy, or booking controls.

Amendments require a documented rationale and review by the project owner and relevant staffing, security, or compliance stakeholders. Amendments MUST update the version and last-amended date, identify affected principles and follow-up decisions, and be checked against existing specifications and implementation. Use semantic versioning: MAJOR for incompatible principle or governance changes, MINOR for new or materially expanded principles or constraints, and PATCH for clarifications that do not change obligations. Every feature review MUST verify applicable constitutional requirements and record any approved exceptions; exceptions MUST be narrow, documented, and approved by the authorized stakeholder.

**Version**: 1.0.0 | **Ratified**: TODO(RATIFICATION_DATE): confirm original adoption date | **Last Amended**: 2026-12-23
