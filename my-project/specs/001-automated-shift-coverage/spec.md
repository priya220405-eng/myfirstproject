# Feature Specification: Automated Call-Off and Shift Coverage

**Feature Branch**: `saishree`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "Define the ShiftSaver Voice MVP for call-offs and staff coverage in senior living communities using the supplied project requirements."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Report a Call-Off (Priority: P1)

As a caregiver or care staff member, I want to report that I cannot work a scheduled shift by speaking on an ordinary phone call, so the community can begin arranging qualified coverage without requiring me to use an app, portal, chat, or keypad.

**Why this priority**: A verified, correctly identified call-off is the trigger for finding coverage and must not expose private schedule information to an unverified caller.

**Independent Test**: Using a synthetic employee with a scheduled shift, place a spoken call, complete the approved identity check, confirm the read-back shift, and verify that one call-off is recorded without keypad or app use.

**Acceptance Scenarios**:

1. **Given** a caller passes the approved identity check and has one scheduled shift, **When** they report the call-off and confirm the read-back, **Then** the system records the correct shift once with a unique event reference and timestamp.
2. **Given** the caller cannot be verified, **When** they ask to report a call-off or ask about their schedule, **Then** the system does not disclose private schedule details or record an unverified call-off and routes the case to an authorized human.
3. **Given** the caller has multiple or unclear scheduled shifts, **When** the system cannot determine which shift they mean, **Then** it asks for clarification and does not record a call-off until the exact shift is confirmed.
4. **Given** the call disconnects after the call-off was recorded, **When** the caller reconnects or the event is retried, **Then** the system resumes or reconciles the case without creating a second call-off.
5. **Given** an employee is using a voice workflow, **When** they interrupt, correct a detail, pause, or ask for a repeat, **Then** the system supports the correction or clarification and does not treat silence or uncertainty as confirmation.
6. **Given** a call requires recording or consent disclosure, **When** the relevant disclosure is due, **Then** the system identifies itself as automated and follows the approved disclosure before recording.

### User Story 2 - Find and Contact Eligible Coverage (Priority: P1)

As a supervisor responsible for an uncovered shift, I want eligible replacement staff identified and contacted in a consistent order, so that coverage can be secured without offering shifts to employees who do not meet the requirements.

**Why this priority**: The central value of the service is securing qualified coverage while respecting each employee's availability and staffing limits.

**Independent Test**: Seed an uncovered synthetic shift and a roster containing eligible and ineligible employees; verify that only eligible employees are ranked and contacted one at a time, with every outcome and exclusion reason available for review.

**Acceptance Scenarios**:

1. **Given** a shift has approved role and certification requirements, **When** candidates are evaluated, **Then** only active, qualified, certified, available employees with no conflicting shift and compliant rest and overtime status can receive an offer.
2. **Given** an employee fails any required qualification, certification, availability, contact-permission, community, overlap, rest, or overtime rule, **When** candidates are evaluated, **Then** that employee is excluded and the applicable reason is recorded.
3. **Given** multiple employees pass every hard eligibility rule, **When** the candidates are ranked using approved criteria, **Then** the same roster and policy always produce the same order and the ranking reasons are recorded.
4. **Given** an offer is unanswered, declined, or results in voicemail or a failed call, **When** the approved response or retry limit is reached, **Then** the outcome is recorded before the next eligible employee is contacted.
5. **Given** an employee does not answer, **When** the offer reaches voicemail, **Then** no private employee or staffing details are disclosed and the system continues according to approved contact policy.
6. **Given** a required staffing policy or threshold has not been approved, **When** the system evaluates or contacts candidates, **Then** it does not guess the missing value and routes the case for human review.

### User Story 3 - Accept and Confirm a Shift Offer (Priority: P1)

As an eligible replacement staff member, I want to hear the shift details and explicitly accept or decline by voice, so I know what work I am agreeing to and whether the shift is confirmed.

**Why this priority**: An offer only solves the staffing gap when an eligible employee explicitly accepts and the assignment is safely confirmed.

**Independent Test**: Present an eligible employee with a spoken shift offer; test decline, acceptance, changed eligibility, and simultaneous acceptances, and verify the employee receives an accurate outcome.

**Acceptance Scenarios**:

1. **Given** an eligible employee answers an offer, **When** the system describes the community, role, date, and working hours, **Then** it asks for an explicit yes or no and does not treat silence or an unclear response as acceptance.
2. **Given** an employee explicitly accepts and still meets all approved rules, **When** the assignment is confirmed, **Then** the employee is notified, the shift coverage status is updated, and further outreach for that shift stops.
3. **Given** an employee's eligibility or the schedule changed after the offer, **When** the employee accepts, **Then** the system rechecks the approved requirements and does not confirm a conflicting or ineligible assignment.
4. **Given** two employees accept the same open shift at nearly the same time, **When** the acceptances are processed, **Then** no more than one employee is confirmed for that shift and any other employee is told it is no longer available.
5. **Given** an employee declines an offer, **When** the response is recorded, **Then** the system does not book that employee and continues with the next eligible employee according to policy.

### User Story 4 - Resolve Exceptions and Review Staffing Activity (Priority: P1)

As an authorized supervisor or staffing coordinator, I want unresolved staffing cases and critical failures escalated with a traceable history, so I can intervene promptly and understand what happened.

**Why this priority**: The system must not leave a staffing shortage, failed verification, or critical error unresolved or imply that coverage exists when it does not.

**Independent Test**: Exercise no-eligible-candidate, cutoff, failed-verification, critical-error, and immediate resident-safety scenarios; verify the authorized supervisor receives the configured escalation and can review the case history.

**Acceptance Scenarios**:

1. **Given** no eligible candidate remains or the approved coverage cutoff is reached, **When** coverage is still unfilled, **Then** the designated supervisor is notified and the case is marked for human intervention.
2. **Given** a verification failure or critical processing error occurs, **When** the system cannot safely continue, **Then** it stops the affected automated action, protects private details, and escalates to an authorized human.
3. **Given** a caller reports an immediate resident-safety concern, **When** that concern is recognized, **Then** the approved human escalation procedure is followed and a replacement booking is not treated as a substitute for immediate operational action.
4. **Given** a supervisor reviews an incident, **When** they access the operational view, **Then** they can see the call-off, coverage state, eligibility and exclusion reasons, call attempts and outcomes, booking result, and escalation history, subject to their access permissions.
5. **Given** an authorized supervisor intervenes, **When** they perform a permitted manual action, **Then** the action and its outcome are recorded in the audit history.

### User Story 5 - Maintain Approved Staffing Information (Priority: P2)

As an authorized administrator, I want staff records, qualifications, certifications, approved staffing policies, and escalation contacts kept current, so coverage decisions use the community's current approved requirements.

**Why this priority**: Correct staffing decisions depend on accurate employee and policy information, but initial synthetic data can support early workflow validation.

**Independent Test**: Update a synthetic employee's status or certification and an approved policy value, then verify the updated information is reflected in subsequent eligibility decisions and that unauthorized users cannot make the change.

**Acceptance Scenarios**:

1. **Given** an authorized administrator updates a staff member's role, certification, availability, or status, **When** a later shift is evaluated, **Then** the current approved information determines eligibility.
2. **Given** an administrator changes an approved staffing rule or escalation contact, **When** a later case uses that rule, **Then** the new approved value is applied and the change is traceable.
3. **Given** a user lacks the required administrative permission, **When** they attempt to view or change protected staff or policy information, **Then** access is denied and the attempt is recorded as required by policy.
4. **Given** a demonstration uses staff or resident information, **When** the data has not been explicitly authorized for that use, **Then** the demonstration uses fictional staff and schedule data and does not collect unnecessary resident information.

### Edge Cases

- Caller identity is uncertain, the identity check fails, or speech recognition cannot reliably capture a correction.
- A caller has no scheduled shift, multiple possible shifts, or a shift that has already been changed or covered.
- A required certification is missing, expired, or becomes invalid after the candidate list is created.
- Availability, contact permission, schedule overlap, rest time, weekly hours, or overtime status changes during outreach.
- No candidate satisfies every hard filter, the approved contact window closes, or the coverage cutoff is reached.
- An offer receives no answer, voicemail, a failed call, an unclear response, or repeated declines.
- Duplicate or out-of-order event notifications arrive, or a call disconnects after a call-off has been recorded.
- Multiple candidates accept before the system finishes processing the first acceptance.
- Required policy values, escalation contacts, or approved data are unavailable.
- A staffing issue may affect immediate resident safety and requires action beyond finding shift coverage.

## Requirements *(mandatory)*

### Scope Boundaries

**In scope for the MVP**:

- Spoken inbound call-offs and spoken outbound shift offers for caregivers and other approved care staff roles.
- Caller verification, scheduled-shift confirmation, deterministic eligibility checks, explainable ranking, sequential offers, and shift confirmation.
- Handling acceptance, decline, no answer, voicemail, failed calls, cutoffs, and escalation.
- Authorized operational review, audit history, and administrator maintenance of approved staffing information.
- Synthetic staff and schedule data for development and demonstration; controlled Phase 2 phone tests may use explicitly consented test participants.

**Out of scope for the MVP**:

- Payroll processing, agency staffing procurement, and automated overtime approval.
- Unapproved changes to an existing workforce-management system.
- Mobile applications, portals, chat, and keypad-dependent workflows for employees.
- Employee discipline, attendance adjudication, clinical decisions, resident-care recommendations, and automated legal or regulatory determinations.

### Functional Requirements

- **FR-001**: Employees MUST be able to report call-offs and receive shift offers using ordinary spoken phone calls without requiring an app, portal, chat, or keypad.
- **FR-002**: The system MUST verify a caller using approved factors before disclosing private schedule details or recording a call-off.
- **FR-003**: The system MUST identify and read back the exact community, role, date, and working hours of the affected shift and obtain confirmation before recording the call-off.
- **FR-004**: The system MUST associate each recorded call-off with a unique event reference and timestamp and MUST prevent retries, duplicate calls, or repeated event notifications from creating duplicate call-offs.
- **FR-005**: Before an offer, the system MUST check active status, role and qualification requirements, valid certifications and training, explicit availability, contact permission, approved community eligibility, shift overlap, minimum rest, weekly hours, and overtime limits.
- **FR-006**: The system MUST exclude any candidate who fails an applicable hard eligibility rule and record the reason for each exclusion.
- **FR-007**: The system MUST rank only eligible candidates using consistent, explainable criteria and record the reason for each ranking. Proposed ranking factors are availability confidence (30%), overtime headroom (25%), relevant role experience and qualifications (20%), proximity or travel feasibility (15%), and equitable distribution of additional shifts (10%); these weights MUST NOT be activated until management approval.
- **FR-008**: The system MUST contact eligible candidates sequentially and MUST follow approved contact windows, retry limits, and coverage cutoffs.
- **FR-009**: A shift offer MUST state the community, role, date, and working hours. Pay information MUST be included only when approved and authorized.
- **FR-010**: The system MUST require an explicit spoken acceptance or decline and MUST NOT treat silence, voicemail, or an uncertain response as acceptance.
- **FR-011**: The system MUST record each call attempt and its outcome, including acceptance, decline, no answer, voicemail, and failed call, before proceeding according to approved policy.
- **FR-012**: Voicemail messages MUST NOT disclose private employee or staffing details.
- **FR-013**: Immediately before confirming a booking, the system MUST recheck current role qualifications, certifications, availability, schedule conflicts, rest, hours, and overtime eligibility.
- **FR-014**: The system MUST confirm no more than one replacement employee for an open shift, notify the successful employee, update the shift coverage status, and stop further outreach after confirmation.
- **FR-015**: The system MUST escalate candidate exhaustion, a reached cutoff, verification failure, critical errors, and immediate resident-safety concerns to the authorized human contact according to approved procedures.
- **FR-016**: The system MUST NOT state or display that a shift is filled until the booking is confirmed.
- **FR-017**: Authorized supervisors MUST be able to review call-offs, coverage status, call attempts and outcomes, transcripts when permitted, candidate exclusion and ranking reasons, booking outcomes, and escalation history, and MUST be able to perform permitted manual interventions.
- **FR-018**: Authorized administrators MUST be able to maintain staff records, roles, qualifications, certifications, approved staffing rules, escalation contacts, and access permissions; the system MUST apply current approved values to later decisions.
- **FR-019**: Access to employee contact details, schedules, certifications, and transcripts MUST be limited to authorized roles and handled according to approved redaction, retention, and access-logging policies.
- **FR-020**: Demonstrations MUST use fictional staff and schedule data by default. Controlled Phase 2 phone tests may use explicitly consented test participants; production rosters and unnecessary resident information MUST NOT be used or collected.
- **FR-021**: Voice conversations MUST support clear read-backs, one question at a time, corrections, interruptions, silence, and requests to repeat or clarify. The system MUST identify itself as automated and follow approved recording and consent disclosures.
- **FR-022**: When an approved policy value or required contact is unavailable, the system MUST NOT substitute an invented value; it MUST stop the affected decision and escalate for human review.

### Key Entities

- **Staff Member**: An employee with an identifier, community affiliation, role, employment status, qualifications, certifications, contact permissions, availability, scheduled hours, and approved overtime limit.
- **Shift**: A scheduled work period with a community, role, required qualifications and certifications, start and end times with time zone, assigned employee, and coverage status.
- **Call-Off**: A verified report that an employee cannot work a specific shift, including its event reference, reason category, time, state, and escalation status.
- **Coverage Attempt**: An ordered contact attempt to an eligible employee, including the offer context, attempt time, outcome, disposition, and permitted transcript reference.
- **Booking**: The confirmed assignment of one eligible employee to an open shift, including the acceptance and confirmation outcome.
- **Staffing Policy**: Management-approved requirements and limits for qualifications, certifications, availability, rest, hours, overtime, contact windows, ranking, retry limits, and cutoffs.
- **Escalation**: A human-review request associated with a call-off or shift, including its trigger, authorized contact, time, and resolution.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In approved Phase 2 voice acceptance tests, 100% of verified participants can report and confirm their shift through ordinary spoken phone interaction without an app, portal, chat, or keypad; Phase 1 simulations use no live telephone calls.
- **SC-002**: In the synthetic eligibility test set, zero offers are made to candidates who fail a required role, qualification, certification, availability, contact, overlap, rest, or overtime rule.
- **SC-003**: Repeated evaluations with identical staff, shift, and approved policy information produce the same candidate order and recorded ranking reasons in 100% of ranking test cases.
- **SC-004**: Duplicate call-off and event-retry tests produce exactly one call-off per reported event, and concurrent acceptance tests produce no more than one confirmed replacement per shift.
- **SC-005**: 100% of test call attempts have a recorded outcome traceable to the related call-off, and authorized supervisors can review the resulting coverage or escalation status.
- **SC-006**: In every test case involving candidate exhaustion, a reached cutoff, failed verification, or a critical error, the designated human escalation path is invoked and the system does not report an unconfirmed shift as filled.
- **SC-007**: Before pilot evaluation, the organization records a baseline and measures time to coverage and supervisor handling time; any numerical improvement target requires stakeholder approval.

## Assumptions

- Phase 1 uses a synthetic roster and schedule. Controlled Phase 2 calls use only explicitly consented test participants; production roster integration is outside this PoC.
- Management will approve identity-verification factors, role-specific qualifications, certification rules, rest and overtime limits, contact permissions and windows, retry limits, cutoffs, ranking weights, and escalation contacts before those values control live decisions.
- The ranking weights in FR-007 are proposals from the supplied brief and remain inactive until approved.
- Approved policy will define the community's local time zone and how overnight, weekend, holiday, and cross-community coverage are handled.
- Recording consent, transcript redaction and retention, privacy obligations, and automated dialing requirements will be reviewed and approved before a pilot.
- Any approved pay information will be available and authorized for inclusion in offers; otherwise, offers omit it.
- An approved human procedure exists for immediate resident-safety concerns. Shift coverage automation does not replace that procedure.
- Synthetic employee and schedule data will be used for development and demonstrations. Any approved Phase 2 test-participant data requires explicit consent and authorization; production employee and resident data are not part of this PoC.
- The pilot will establish baseline staffing and supervisor-effort measures before numerical improvement targets are set.
- For an overnight shift, `work_date` is interpreted as the Carecenter-local date on which the shift starts; the end instant may fall on the following local date.

## Recommended Low-Cost PoC Technical Stack

**Status**: These are non-binding implementation recommendations for the proof of concept (PoC), not production requirements or approved staffing policy.

| Component | Recommendation | Purpose and PoC boundary |
|---|---|---|
| Phone network | Ordinary inbound and outbound calls | Live telephone calls are limited to controlled Phase 2 phone testing. |
| Voice AI | Retell AI | Handles speech recognition, voices, and call interaction; natural telephone conversations are limited to controlled Phase 2 testing. The language model does not decide identity, eligibility, policy compliance, ranking, or booking. |
| Inbound voice agent | Retell Agent 1 | Handles caregiver and care-staff call-offs. |
| Outbound voice agent | Retell Agent 2 | Makes sequential shift-coverage offers to eligible candidates. |
| Backend | Python with FastAPI | Handles voice-service events, business rules, and workflow orchestration. All identity, qualification, eligibility, ranking, and booking decisions remain deterministic backend decisions. |
| Database | SQLite | Stores fictional or explicitly approved PoC staff, shifts, availability, call-offs, cases, offers, bookings, and audit records. |
| Scheduling engine | Python | Applies deterministic eligibility and candidate ordering and performs demonstration overtime checks using approved configuration. It does not decide legal eligibility or define operational labor policy. |
| Phone number | One Retell number for inbound and outbound | Reuse one number for controlled Phase 2 testing only, subject to provider and regional support. |
| Initial development | Local computer | Supports initial development without requiring a hosted backend. |
| API hosting | AWS EC2 Ubuntu instance | Provides a publicly reachable HTTPS endpoint for approved Retell browser custom functions and Phase 2 webhooks. The selected instance is `t3a.medium` (2 vCPUs, 4 GiB RAM) with 8 GiB of persistent EBS storage. Confirm current regional availability, storage configuration, and pricing before deployment. See [AWS T3/T3a instance information](https://aws.amazon.com/ec2/instance-types/t3/). |
| Database hosting | SQLite file on the EC2 instance's persistent storage | Keep the database local to the FastAPI host. Back up the file and test restores. A single VM is a PoC constraint, not a highly available production database. |
| Manager dashboard | Python with Streamlit, hosted on Streamlit Community Cloud | Shows call-offs, unresolved gaps, permitted transcripts and outcomes, and shift status. It accesses the backend over HTTPS and does not connect directly to the SQLite file. |
| Testing | Retell chat and simulation first; browser audio only if approved | Phase 1 uses browser-based chat/simulation and does not place live telephone calls or incur telephony charges. Chat may be billed per turn and browser audio may be billed per minute; verify current billing and approve any such costs before use. |

### PoC phase and cost controls

- **Phase 1** uses browser-based chat or simulation and MUST NOT place live PSTN/telephone calls or incur telephony charges. Browser-audio tests are allowed only if separately approved after verifying their current metered cost; they MUST NOT use PSTN.
- Retell chat or browser audio may have separate usage charges. Verify current provider billing and obtain approval before running any billed test.
- **Phase 2** may use the single Retell phone number for controlled inbound and outbound phone tests only after regional support, provider charges, and test-participant consent are confirmed.
- Before enabling a publicly reachable backend, confirm AWS compute, EBS storage, networking, and data-transfer costs and approve the deployment budget. No price is assumed by this specification.
- Protect the public HTTPS endpoint and credentials; the dashboard MUST retrieve information through the backend and MUST NOT access the SQLite file directly.

### Proposed SQLite PoC data model

The following model is a PoC recommendation. Use fictional/demo records by default; do not copy a production roster. All event times are stored as UTC instants where applicable and displayed using the configured Carecenter time zone.

#### Carecenter

One configured demonstration Carecenter.

| Field | Meaning and validation |
|---|---|
| `carecenter_id` | Stable primary key. |
| `display_name` | Fictional/demo label. |
| `timezone` | Valid IANA time-zone name used to interpret shift dates and contact windows. |

#### Employee

Fictional cashier or stocker, or an explicitly consented test participant for controlled Phase 2 calls.

| Field | Meaning and validation |
|---|---|
| `staff_id` | Stable primary key; not a real employee identifier. |
| `carecenter_id` | Foreign key to the demonstration Carecenter. |
| `display_name` | Synthetic or explicitly approved test name. |
| `employee_code` | Synthetic verification identifier; unique in the demo roster. |
| `staff_mobile_number` | Optional; synthetic by default. Available only for authorized call operations and excluded from ordinary dashboard responses. Separate manager access MUST be authorized and audited. |
| `roles`, `qualifications`, `certifications` | Demo role, training/qualification set, and required certification status. |
| `active`, `contact_allowed` | Hard eligibility flags; both MUST be true before an offer. |
| `weekly_hours_limit`, `overtime_limit` | Clearly labeled demonstration values, not legal or operational policy. |

#### Availability

Availability periods associated with an employee. A candidate must be explicitly available for the entire replacement shift.

| Field | Meaning and validation |
|---|---|
| `availability_id` | Stable primary key. |
| `staff_id` | Foreign key to Employee. |
| `starts_at`, `ends_at` | ISO 8601 instants; start MUST be before end. |
| `available` | Explicit opt-in status for the interval; the interval MUST cover the entire shift to qualify. |

#### Shift

One synthetic cashier or stocker assignment for an employee on a particular day. Store one row per employee shift; separate shifts on the same date use separate rows.

| Field | Meaning and validation |
|---|---|
| `shift_id` | Stable primary key. |
| `carecenter_id` | Foreign key to Carecenter. |
| `staff_id` | Foreign key to Employee identifying the employee originally scheduled for the shift. |
| `work_date` | Carecenter-local calendar date on which the shift starts. |
| `role`, `required_qualifications` | Requirements a replacement candidate must satisfy. |
| `starts_at`, `ends_at` | ISO 8601 instants with start before end; display them in the Carecenter time zone. For an overnight shift, `ends_at` may fall on the following local date. |
| `status` | One of `scheduled`, `open`, `filled`, or `unresolved`. |

Prevent duplicate daily assignments with uniqueness on (`staff_id`, `work_date`, `starts_at`, `ends_at`). A shift's start and end instants MUST be interpreted using the Carecenter's configured time zone. For overnight shifts, `work_date` means the local date on which the shift starts.

#### CoverageCase

Tracks one inbound call-off interaction or its Phase 1 simulation, including cases where verification fails before a CallOff can be recorded.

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
| `staff_id`, `shift_id` | Required foreign keys matching the verified case and the employee originally assigned to the shift. |
| `reason_category` | Optional controlled category; do not retain free-form sensitive detail. |
| `confirmed_at` | UTC timestamp of confirmation. |
| `idempotency_key` | Unique per confirmed call-off operation. |

#### Supporting coverage and audit records

- **CoverageAttempt** records the candidate, sequence, case and shift, attempt time, outcome, disposition, and a permitted transcript reference. Do not expose phone numbers or transcripts to unauthorized dashboard users.
- **Booking** records the shift, accepted employee, acceptance and confirmation times, and outcome. The PoC MUST prevent more than one confirmed replacement booking for the same shift.
- **AuditEvent** records the case, event type, timestamp, and non-sensitive decision or escalation reason needed to trace eligibility, exclusions, attempts, bookings, and human interventions.
