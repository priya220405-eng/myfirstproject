# StoreStaff Voice

**Software Requirements Document**  
**Dollar Tree Store Shift Call-Off & Coverage Voice Agent**

**Version:** 1.0 — Draft for stakeholder review  
**Date:** 21 December 2026

## 1. Executive summary

StoreStaff Voice is a phone-first AI agent for Dollar Tree store staffing. When a cashier or stocker calls off, the agent verifies the employee, records the absence, identifies eligible replacements, calls them sequentially, and books the first confirmed acceptance.

If coverage cannot be secured before a defined deadline, the agent escalates to the store manager or supervisor. Staff interact by ordinary spoken phone calls, not a portal or chat.

### Business goals

- Reduce manager time spent on emergency calls.
- Shorten the time required to secure coverage.
- Reduce unfilled shifts.
- Avoid unnecessary overtime or agency staffing.

> This is a proposed solution, not a statement of an existing Dollar Tree deployment or policy.

## 2. Scope and boundaries

### In scope (MVP)

- Inbound natural-language call-off for cashier and stocker shifts.
- Employee verification and scheduled-shift confirmation.
- Deterministic eligibility checks, ranking, and sequential outbound offers.
- Accept, decline, no-answer, and voicemail handling.
- Conflict prevention and booking.
- Supervisor escalation, audit history, call outcomes, and a Streamlit dashboard.
- Synthetic roster and schedule for development and demonstration.

### Out of scope for MVP

- Payroll processing.
- Agency worker procurement.
- Automated overtime approval.
- Unapproved changes to corporate workforce-management systems.
- Staff mobile apps or text-based chat.
- Keypad-dependent workflows.
- Automatic discipline or attendance adjudication.
- Automated legal eligibility determinations.

## 3. Users and stakeholders

| Actor | Responsibility |
|---|---|
| Store cashier / stocker | Reports inability to work and confirms a shift by voice. |
| Available staff member | Receives a spoken offer and accepts or declines. |
| Store manager / supervisor | Handles exceptions, policy overrides, and unresolved gaps. |
| Administrator | Maintains the roster, roles, thresholds, escalation contacts, and access. |

## 4. End-to-end workflow

1. The employee calls the dedicated store phone number and speaks naturally.
2. The agent verifies identity using approved factors and identifies the scheduled shift.
3. The agent reads back the shift and obtains confirmation.
4. The backend logs the call-off once with an audit record.
5. The backend filters and ranks eligible, available staff.
6. The agent calls the top-ranked candidate and describes the role, store, start time, and end time.
7. A decline, voicemail, unanswered call, or timeout is recorded and the next candidate is tried.
8. The first valid acceptance triggers an atomic booking and schedule update.
9. Outbound outreach stops after a successful booking.
10. If the deadline or candidate list is exhausted, the supervisor is called and the incident is flagged.

## 5. Functional requirements

| ID | Requirement | Priority |
|---|---|---|
| FR-01 | Accept inbound speech calls without keypad or app dependency. | Must |
| FR-02 | Verify the caller before disclosing private schedule details or changing a shift. | Must |
| FR-03 | Identify and confirm the exact shift, store, role, date, and time. | Must |
| FR-04 | Persist call-offs with a unique event ID and audit timestamp; prevent duplicate records. | Must |
| FR-05 | Filter candidates by role or skills, availability, overlap, rest period, and overtime rules. | Must |
| FR-06 | Rank remaining candidates deterministically with explainable reasons. | Must |
| FR-07 | Place outbound offers one at a time, respecting contact windows and retry limits. | Must |
| FR-08 | Detect and log acceptance, decline, no-answer, voicemail, and failed calls. | Must |
| FR-09 | Revalidate eligibility and atomically book the first confirmed acceptance. | Must |
| FR-10 | Notify the successful employee and update the shift status. | Must |
| FR-11 | Escalate on exhaustion, time cutoff, verification failure, or critical error. | Must |
| FR-12 | Display call-offs, call attempts, outcomes, transcripts, and coverage status. | Must |
| FR-13 | Allow authorized supervisor review and manual intervention. | Should |
| FR-14 | Support cashier and stocker-specific qualification rules and peak coverage needs. | Should |

## 6. Eligibility and ranking rules

### Hard filters

A candidate must pass every hard filter:

- Correct role and required training.
- No overlapping shift.
- Explicit availability.
- Sufficient minimum rest.
- Weekly hours and overtime within approved limits.
- Permission to contact the employee.
- Active employee status at an eligible store.

A failed hard filter cannot be overridden by a score.

### Proposed weighted ranking

After filtering, rank candidates using:

| Factor | Weight |
|---|---:|
| Availability confidence | 30% |
| Overtime headroom | 25% |
| Relevant role experience | 20% |
| Proximity or travel feasibility | 15% |
| Equitable distribution of extra shifts | 10% |

All weights and thresholds must be configurable and require manager approval. The system must log the reason for each exclusion and rank.

Immediately before booking, recheck schedule conflicts, hours, and rest. Acquire a shift-level lock or use a transactional compare-and-set. A second acceptance must not create double coverage.

## 7. Voice experience and conversation requirements

- Use brief, natural spoken prompts.
- Ask one question at a time and read back critical details.
- Support interruptions, silence, corrections, repeated answers, and speech-recognition uncertainty.
- Never claim a shift is filled until the booking API confirms success.
- Include the store, role, shift date, start time, end time, and any approved pay information.
- Ask for an explicit yes or no.
- On voicemail, do not disclose sensitive details; record the outcome and continue according to policy.
- If identity is uncertain, stop self-service processing and escalate without revealing private data.
- Clearly identify the system as an automated voice assistant.
- Follow approved recording and consent disclosures.

## 8. Architecture and responsibilities

| Layer | Responsibility |
|---|---|
| Phone network | Handle inbound and outbound ordinary telephone calls. |
| Retell AI | Provide voice interaction, ASR/STT, TTS, call handling, function invocation, and event delivery. |
| Python / FastAPI | Verify callers, look up shifts, log call-offs, filter and rank candidates, book shifts, escalate issues, and handle webhooks. |
| Data store | Store rosters, schedules, eligibility rules, call states, booking transactions, and audit logs. |
| Streamlit | Provide an authorized operational dashboard and demonstration interface. |

**Design principle:** Retell is the mouth and ears; Python is the brain.

The language model must not decide eligibility, identity, overtime compliance, or final booking.

## 9. Backend API and function contracts

| Function / endpoint | Inputs (illustrative) | Output |
|---|---|---|
| `verify_caller` | `call_id`, `employee_identifier`, `verification_evidence` | `verified`, `staff_id`, `reason` |
| `get_shift` | `staff_id`, `shift_reference` | `shift_id`, `store`, `role`, `start`, `end`, `status` |
| `log_call_off` | `shift_id`, `staff_id`, `reason_category`, `idempotency_key` | `call_off_id`, `status` |
| `get_candidates` | `shift_id`, `current_time` | Ranked eligible staff IDs and reason codes |
| `book_shift` | `shift_id`, `candidate_id`, `acceptance_call_id`, `idempotency_key` | `booked`, `booking_id`, or `conflict` |
| `POST /webhooks/retell` | Signed event payload | Acknowledgment and persisted event |

All mutating endpoints must:

- Validate structured payloads with Pydantic.
- Authenticate requests.
- Use idempotency keys.
- Return explicit error codes.
- Verify webhook signatures and replay protection according to the selected platform integration.

## 10. Data requirements

### Staff

ID, name, phone number, store affiliation, role, certifications, status, contact preferences, availability, scheduled hours, and approved overtime cap.

### Shift

ID, store or unit, role, start and end times with time zone, assigned staff, required qualifications, peak-period requirements, and coverage status.

### Call-off

Event ID, source call, verified staff ID, affected shift, timestamps, state, and escalation details.

### Outbound attempt

Candidate, sequence, call ID, attempt time, outcome, transcript reference, and disposition.

### Booking

Shift, accepted staff, confirmation time, transaction status, and audit record.

Use twelve fictional staff records and one week of synthetic shifts for the prototype. Include overtime, conflicts, insufficient rest, missing qualifications, duplicate call-offs, and simultaneous acceptances. Do not use real employee data in demonstrations without authorization.

## 11. State model and exceptions

### Call-off states

`RECEIVED → VERIFYING → LOGGED → SEARCHING → OFFERING → FILLED or ESCALATED`

Also support `FAILED_REVIEW` for incomplete verification.

### Outbound attempt states

`QUEUED`, `DIALING`, `ANSWERED`, `ACCEPTED`, `DECLINED`, `VOICEMAIL`, `NO_ANSWER`, `FAILED`

### Exception handling

- **Dropped inbound call after logging:** Resume safely; do not duplicate the call-off.
- **Candidate accepts after another candidate books:** Politely state that the shift is no longer available.
- **Duplicate or out-of-order webhook:** Deduplicate and reconcile from persisted state.
- **Schedule changes during outreach:** Revalidate before each offer and booking.
- **No candidates or cutoff:** Escalate promptly.
- **Repeated API failure or invalid verification:** Escalate promptly.

## 12. Security, privacy, and policy controls

- Use role-based dashboard access.
- Encrypt transport and protect credentials.
- Apply least-privilege access to employee phone numbers and schedules.
- Configure retention, transcript redaction, and access logging.
- Require manager approval for verification methods, overtime thresholds, rest requirements, and calling windows.
- Review applicable call-recording consent, automated dialing, employment, and privacy requirements before pilot.
- Obtain legal and employer approval.
- Do not allow unsupervised override of labor rules.
- Require human review for disputed or ambiguous cases.

## 13. Nonfunctional requirements and acceptance criteria

| Area | Acceptance test / target |
|---|---|
| Reliability | Duplicate webhook and dropped-call tests produce one call-off and at most one booking. |
| Correctness | No ineligible employee receives an offer in hard-filter test cases. |
| Voice usability | Complete inbound call-off without typing or keypad; handle interruption and correction. |
| Escalation | Notify the supervisor when no candidate qualifies or the cutoff is reached. |
| Observability | Every attempt has a timestamp, outcome, and traceable call-off ID. |
| Latency | Measure turn response time and outbound start delay; set a numerical SLA after the pilot baseline. |
| Security | Unauthorized requests fail; verification failure exposes no shift details. |
| Accessibility | Use clear spoken language, repeat or clarify prompts, and provide human handoff. |

## 14. Delivery plan and test milestones

1. **Phase 1:** Implement FastAPI JSON endpoints, Pydantic validation, a tunnel, and a Retell test call.
2. **Phase 2:** Add five custom-function JSON schemas and verification policy.
3. **Phase 3:** Create a synthetic roster and schedule, deterministic ranker, and at least five unit tests.
4. **Phase 4:** Implement inbound and outbound scripts, a sequential dialer, state persistence, and booking transactions.
5. **Phase 5:** Build Streamlit tables and filters, call audit view, end-to-end demo, and failure testing.

## 15. Open decisions for stakeholder approval

- Authorized schedule system and whether write-back integration is available.
- Employee verification factors and the failure escalation path.
- Exact overtime, rest, shift-length, skill, and cross-store eligibility policies.
- Candidate contact order, retry count, calling hours, and cutoff before shift start.
- Supervisor contact hierarchy and escalation service-level target.
- Recording and consent language, transcript retention, and privacy requirements.
- Pilot stores, success metrics, and baseline staffing costs.

## 16. Glossary

- **Call-off:** Employee reports inability to work an assigned shift.
- **Shift:** Scheduled work block with date, times, store, and role.
- **Unit:** Store location.
- **Acuity:** Role-specific staffing capability or skill requirement.
- **Peak period:** Higher staffing-demand interval.
- **OT:** Overtime.
- **Rest / turnaround:** Minimum time between shifts.
- **ASR / STT:** Speech recognition.
- **TTS:** Speech synthesis.
- **Webhook:** Event HTTP callback.
- **Idempotency:** Repeating a request has no additional effect.
- **Escalation:** Transfer of an unresolved decision to a human supervisor.

## Development setup

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
source ~/.zshrc

uv python install 3.15
uv run --python 3.15 python --version

uv tool install specify-cli
specify init . --integration copilot
```
