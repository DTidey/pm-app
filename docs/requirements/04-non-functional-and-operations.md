# Non-functional Requirements and Operations

| | |
|---|---|
| **Document** | 04-non-functional-and-operations.md — part of the Project and Portfolio Management Service document set |
| **Version** | 0.6 (split from Requirements and Functional Specification v1.11, revised for decisions DEC-15–DEC-31, the independent review and its re-check) |
| **Date** | 2026-12-02 |
| **Status** | Draft for review |
| **Owner role** | Service owner |

## How to read this document

This document holds these items (revised 2026-12-02, R-012, R-039):

- sign-in and user lifecycle requirements
- quality requirements
- the Okta configuration
- operating targets and recovery
- user-interface quality (responsive behaviour, accessibility, browsers, time display)
- session policy
- the operating contracts OPS-01–OPS-04.

The status markers C (Confirmed), P (Proposed) and O (Open) have the meaning given in 00-overview, requirement-status legend. Numbers in square brackets, for example [4], refer to the shared references list in 00-overview.

Related material in other documents:

- Scope statements SC-06 (Okta sign-in), SC-07 (Linux server) and SC-08 (polished, responsive application): refer to 01-work-management.
- UX-01 (C / P) and the validation and loading limits (C / P): refer to 01-work-management, UX-01 and "Proposed validation and loading limits". (revised 2026-12-04, DEC-31) Superseded by DEC-31: "UX-01 and the proposed validation and loading limits".
- Roles, permissions and suspension effects on access: refer to 03-access-control (AC-01–AC-27).
- Technical deployment, identity implementation (ID-01), the policy boundary (POL-01–POL-03), background jobs (JOB-01–JOB-05), the SES-01 implementation, CSP-01 and LOCAL-01/02: refer to ARCHITECTURE.md.
- Acceptance tests: access and identity tests AT-20–AT-24 are in 03-access-control. Lifecycle, quality and operations tests AT-30–AT-37 are in 06-delivery-and-acceptance.
- Tests for the 2026-12-02 review changes in this document (OPS-03, OPS-04, SES-01, the OPS-02 automation option and the operating targets) are in 06-delivery-and-acceptance, AT-120–AT-139. (added 2026-12-02, R-012, R-039) DEC-31.3 does not adopt the OPS-02 automation option, so AT-135 is not adopted. (added 2026-12-04, DEC-31)
- Decisions DEC-09 (session and offboarding), DEC-11 (operations), DEC-15 (stack), DEC-17 (real-time), DEC-28 (independent review decisions), DEC-29 (re-check decisions) and OI-04: refer to 07-decision-register. (revised 2026-12-02, DEC-28, DEC-29) DEC-30 (live-event fan-out in PostgreSQL) is also in 07-decision-register. (added 2026-12-02, DEC-30) DEC-31 (answers to the remaining open items) is also in 07-decision-register. DEC-31.1 selects DEC-09 and DEC-11. DEC-31.3 closes OI-04. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "and open item OI-04".

## 1 Okta sign-in and user lifecycle

**AU-01  C.** Use Okta as the organisational sign-in provider.

**AU-02  C.** An assigned Okta user is admitted automatically at the first successful sign-in and receives a service profile. No separate service invitation or admission approval is required.

**AU-03  C.** Maintain application teams and team memberships locally, managed by service administrators. Automatic group-to-team synchronisation is not selected.

### 1.1 Proposed integration and sign-in sequence

This section has C and P parts. Each part has its own marker. (revised 2026-12-04, DEC-31)

P: Use an Okta-hosted redirect with OpenID Connect and the Authorization Code flow for the web application. This is a proposed integration choice. Okta is the confirmed provider. Okta recommends hosted redirect for most integrations. [1]

- Start sign-in through a maintained OIDC integration library. The configured Okta application controls which users are assigned access. Confirm the organisation's sign-on policy in deployment. The library choice belongs to ARCHITECTURE.md (DEC-15).
- C (ID-01 by DEC-06): On return, validate the authentication response before you admit the user. Verify the token signature and the expected issuer, audience, expiry and nonce. P: Also validate the request/response state. C (ID-01 by DEC-06): Do not treat an unverified token payload as proof of identity. [2] (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker of its own and was P under the section 1.1 P paragraph.
- C (ID-01 by DEC-06): ID-01 (refer to ARCHITECTURE.md) requires exact validated issuer/subject matching, database uniqueness and no email fallback in any lookup/create/update path. Email and display name remain mutable profile attributes. Review the chosen library's defaults and run identity separation/concurrency checks. [25] (revised 2026-12-02, DEC-15) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- C: Create a Portfolio viewer profile. Administrators grant Contributor access locally. C (AC-01, AC-12, AC-16, AU-03, ID-01 by DEC-06): Admission adds no administrator privilege, team membership or restricted-project grant. Repeat/concurrent first sign-ins reuse the same profile. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker of these two sentences was "P".
- C (ID-01 by DEC-06, SES-01 by DEC-09, AC-04): Establish the application session after successful validation and profile handling. Do a check of the current local roles and project permissions for each protected request. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker of its own and was P under the section 1.1 P paragraph.

### 1.2 Administration and account changes

C (ID-01 by DEC-06, AC-16): Provision the initial administrator explicitly through an operator command only (refer to 03-access-control, AC-16, and ARCHITECTURE.md, ID-01). Deployment configuration must not provision an administrator. Do not give administrator privileges to the first person who signs in. Administrators must control subsequent role changes. (revised 2026-12-02, R-036) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".

> Superseded (R-036): "Provision the initial administrator explicitly through controlled deployment configuration or an operator command."

P: Retain references to people who authored comments or owned work after deactivation. C (DEC-04): Remove inactive users from new-assignment choices. P: Team creation, membership changes and user administration must preserve existing work references. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker of "Remove inactive users from new-assignment choices." was "P".

C (AC-04, SES-01 and OPS-02 by DEC-09): A suspended local profile cannot use an existing session for protected requests. P: A suspended local profile cannot establish a new application session. Do a check of the local state at the two points. Successful Okta authentication does not clear suspension. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "P: A suspended local profile cannot establish a new application session or use an existing session for protected requests."

C (AC-27 by DEC-31.4): Suspension also closes the user's open live-update connections (refer to 03-access-control, AC-27). (added 2026-12-02, DEC-17) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".

### 1.3 Session end and offboarding

Superseded by DEC-31: the heading was "1.3 Session end and offboarding remain deployment decisions". DEC-09 and DEC-31.3 decide the session limits, the leaver process, its operator and the revocation window. (revised 2026-12-04, DEC-31)

P: Local sign-out ends the application session. Okta and application sessions are distinct. The end of one session is not proof that the other session also ended. [4] C (OPS-02 by DEC-09): Do not promise that removing an Okta assignment instantly ends an existing application session. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker of "Do not promise that removing an Okta assignment instantly ends an existing application session." was "P".

C (DEC-09, DEC-31.1, DEC-31.3): The Okta configuration in section 3 and SES-01 in section 4 set a 30-minute idle limit and an 8-hour absolute limit. They also set coordinated Okta unassignment plus local suspension. The requester is the operator for leaver suspension and Okta unassignment. The revocation window is one business day. P: They also propose local sign-out. O: The organisation must confirm its session policy. (DEC-09) (revised 2026-12-04, DEC-31) Superseded by DEC-31: "P: The Okta configuration in section 3 and SES-01 in section 4 propose a 30-minute idle limit and an 8-hour absolute limit. They also propose local sign-out, and coordinated Okta unassignment plus local suspension. O: The organisation must confirm its session policy, offboarding ownership and required revocation window."

C (SES-01 by DEC-09): Use secure server-managed sessions. P: Use HTTPS and protected secret configuration. Do not store Okta passwords in the service. C (DEC-09, DEC-11, DEC-31.5): Section 3 of this document defines the identity settings. ARCHITECTURE.md defines the deployment settings. In both, each part has its own marker: C parts are confirmed, P parts are proposed and O parts are open. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "P: Use HTTPS, secure server-managed sessions and protected secret configuration." Superseded by DEC-31: "Section 3 of this document defines the proposed identity settings. ARCHITECTURE.md defines the proposed deployment settings."

Verification: AT-20–AT-24 (refer to 03-access-control) and AT-30, AT-35 (refer to 06-delivery-and-acceptance).

## 2 Proposed quality requirements

This section has C, P and O parts. Each bullet has its own marker. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "This section has C and P parts."

- P: Preserve records across restarts. Back up the configuration, protect secrets and document a tested restore procedure. C (DEC-31.5): the central database service backs up the database. C: Meet the 24-hour RPO and four-business-hour RTO in section 5. (revised 2026-12-02, DEC-31.5) Superseded by DEC-31.5: "P: … Back up the database/configuration …"
- P: Use HTTPS and protect state-changing requests and stored text with the controls appropriate to the selected stack. C (SES-01 by DEC-09): Do not log tokens or session secrets. P: Do not log passwords or restricted comment bodies. Record useful operational errors and access-administration events. C (DEC-28.5): Access-administration events also go to the off-host security log (OPS-03, section 7.2). C (OPS-04, DEC-37.3): OPS-04 (section 7.2) defines telemetry and log redaction. (revised 2026-12-02, R-012, R-039) (revised 2026-12-04, DEC-31) Superseded by DEC-31: "P: … Do not log passwords, tokens, session secrets or restricted comment bodies. … Access-administration events also go to the off-host security log (OPS-03, section 7.2). …" (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of "OPS-04 (section 7.2) defines telemetry and log redaction." was "P".
- C (DEC-11, DEC-31.1, SC-08): Support keyboard operation, labelled controls, clear focus and validation messages, and status changes without dragging. Section 6 sets browser coverage, responsive layouts and WCAG 2.2 AA as the accessibility target. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "P: … Section 6 proposes browser coverage, responsive layouts and WCAG 2.2 AA as the accessibility target."
- C: Section 5 defines the recovery objectives, support hours and closure exclusions. The development team operates the whole service. C (DEC-11, DEC-14, DEC-31.1): Section 5 also defines the selected workload, performance and availability targets. C (live-update metric, DEC-37.3): Section 5 also defines the live update delivery target. P: The definition of an active concurrent user for the workload measurement. O: Supply annual excluded dates and agree incident-clock rules. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "P: Workload, performance and availability targets remain proposals." (revised 2026-12-06, DEC-37) Superseded by DEC-37: "P: The live update delivery target (a scope-note item of DEC-31.4) and the definition of an active concurrent user for the workload measurement."

## 3 Okta configuration and session policy

C: Users assigned to this application in Okta are admitted automatically and receive a local profile at their first successful sign-in. Teams and project grants remain locally administered. The settings in the table that follows are proposed implementation details. C (DEC-09, DEC-31.1): The parts of the table that are marked C are confirmed. (revised 2026-12-04, DEC-31)

| Setting | Proposed configuration |
|---|---|
| Application integration | OIDC Web Application with Okta-hosted redirect sign-in and Authorization Code flow. Use PKCE where the chosen maintained integration library supports it. Keep confidential client credentials on the server. [1, 17] |
| Issuer | Use the built-in org authorization server for this sign-in and local-session design, unless the Okta administrator requires otherwise. Obtain the exact issuer/discovery configuration from IT. Do not assume /oauth2/default. [16] |
| Scopes and token use | Request openid, profile and email. Validate the ID token through the integration library. Use local application sessions for this web service. Org-server access tokens are not this application's API access tokens. [2, 16] |
| Redirect addresses | Register the exact HTTPS callback. The callback is `https://<service-host>/auth/callback` (refer to ARCHITECTURE.md, section 4.1). If Okta logout is enabled, also register the return address of the signed-out page that ARCHITECTURE.md, section 4.1 defines. `<service-host>` is a placeholder. IT supplies the real hostname. (revised 2026-12-02, R-037) Superseded (R-037): "for example https://projects.example.org/auth/oidc/callback/ … for example https://projects.example.org/signed-out/". |
| Assignments and environments | Assign an approved Okta group or named users for admission. Use separate test/production registrations and secrets. C: Administrators assign Contributor access locally. App assignment does not grant it. |
| MFA and credentials | Apply the organisation's Okta sign-on/MFA policy. Use Okta for user authentication and protect local administrator bootstrap. Do not add ordinary local-password sign-in. |
| Application session | C (SES-01 by DEC-09, DEC-31.1): Use a server-managed session. The defaults are 30 minutes inactivity and eight hours absolute. Apply the SES-01 two-clock rule (section 4). Background refresh, polling and live-update traffic never count as activity. P: Use secure HTTP-only cookies and CSRF protection. (revised 2026-12-02, DEC-15, DEC-17) (revised 2026-12-04, DEC-31) Superseded by DEC-31: "P: Use a server-managed session. The 30-minute inactivity and eight-hour absolute defaults need approval. …" |

### 3.1 Logout and offboarding

P: The normal sign-out action ends the local application session and shows a signed-out page. Leave the broader Okta session unchanged unless organisational policy requires otherwise. A subsequent sign-in can possibly use existing SSO. Okta and local sessions are separate. [4]

C (OPS-02 by DEC-09, DEC-31.3): The initial leaver process performs both Okta unassignment and local profile suspension. Once suspension is committed, the next protected request is denied, including requests using an existing session. P: Successful Okta authentication must not reactivate that profile. C (DEC-31.3): This is a manual operating process, not automatic synchronisation from Okta. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "P: The initial leaver process performs … This is a proposed manual operating process, not automatic synchronisation from Okta."

C (DEC-09, DEC-31.1, DEC-31.3): The requester performs that process. The revocation window is one business day. There is no automatic revocation. O: Obtain the real issuer, client settings, assignments, callbacks and secret-delivery method through the organisation's normal channels. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "O: The identity owner must approve that process, confirm the required revocation window and identify who performs it. If automatic revocation is required, design the supported integration explicitly."

OPS-02 in section 7 describes the automation option. DEC-31.3 does not adopt it. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "OPS-02 in section 7 describes the proposed automation option."

## 4 Session activity policy

**SES-01 (policy)  C.** (revised 2026-12-04, DEC-09, DEC-31.1) Superseded by DEC-31: the marker was "P". This section holds the policy level of SES-01. The implementation contract (storage, server time, concurrency handling) is in ARCHITECTURE.md, SES-01. (revised 2026-12-02, DEC-15, DEC-17)

- Each application session has two separate server-side clocks: the time of authentication (authenticated_at) and the time of the last user activity (last_user_activity_at).
- The defaults are 30 minutes idle and eight hours absolute (DEC-09). (revised 2026-12-04, DEC-31) Superseded by DEC-31: "The working defaults are 30 minutes idle and eight hours absolute. These defaults need approval under DEC-09."
- Reject a protected request at either deadline or after local suspension.
- Only server-classified user navigation, explicit filter/search actions and successful interactive form actions refresh inactivity.
- Background refresh, notifications, export-status polling and heartbeats do not refresh inactivity.
- Live-update traffic, received live events and live-connection heartbeats are never user activity (refer to 01-work-management, RT-05).
- Never reset the absolute clock during token or background refresh.
- The web client uses the same API as other callers (DEC-15, DEC-19). The server must therefore tell user actions apart from background requests. Requests that the client makes without a user action count as background.
- When either deadline passes, the server also closes the session's live-update connections (refer to 03-access-control, AC-27).
- The idle clock measures activity in the first-party web client. It does not prove that a person is present. (added 2026-12-02, R-035)
- A request to a background route never counts as user activity, even when it carries the client's user-action marker (refer to ARCHITECTURE.md, SES-01). (added 2026-12-02, R-035)
- The recorded activity time can lag the last user action by up to 30 seconds (refer to ARCHITECTURE.md, SES-01). The idle deadline therefore includes a 30-second tolerance. A session never ends earlier than one full idle period after the last user action. It can end up to 30 seconds late. DEC-09 approves this tolerance. (revised 2026-12-02, N-010) (revised 2026-12-04, DEC-31) Superseded by DEC-31: "This tolerance needs approval under DEC-09."
- Superseded (N-010): "A session can therefore end up to 30 seconds before a full idle period has passed."
- All browser tabs that use one session share its clocks. A user action in any tab refreshes the idle clock for the session. Background traffic in any tab never does. (added 2026-12-02, R-035)
- Tests must cover user actions near each deadline, concurrent requests, background routes that carry the marker and user actions in another tab (refer to 06-delivery-and-acceptance). (added 2026-12-02, R-035)

Verification: AT-35 (refer to 06-delivery-and-acceptance).

## 5 Operating targets and recovery

C: Support hours are Monday–Friday, 09:00–17:00 Europe/London, excluding the organisation's observed bank holidays and Christmas closure. O: Supply annual excluded dates. C (DEC-11, DEC-14, DEC-31.1): The workload, performance and availability targets in the table are selected. P: Resources and the definition of an active concurrent user remain proposals. C (live-update metric, DEC-37.3): The live update delivery target in the table is selected. C (DEC-31.5): the central database service provides the database backups, point-in-time recovery and database restore. (revised 2026-12-02, DEC-31.5) Superseded by DEC-31.5: "P: Workload, resources, performance, availability and backup procedures remain proposals." (revised 2026-12-04, DEC-31) Superseded by DEC-31: "P: Workload, resources, performance and availability remain proposals." (revised 2026-12-06, DEC-37) Superseded by DEC-37: "P: Resources, the live update delivery target (a scope-note item of DEC-31.4) and the definition of an active concurrent user remain proposals."

| Area | Target and requirement status |
|---|---|
| Representative workload | C: About 50 contributors, 200–300 portfolio readers and 20–30 active users combined. C (FIX-02 by DEC-14, DEC-31.1): Do the tests with 350 accounts/30 mixed active users. Use 20 teams, 500 projects, 50,000 tasks, 250,000 comments and a 5,000-task board. P: The definition of an active user for this measurement (00-overview, glossary, active concurrent user). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker of "Do the tests with 350 accounts/30 mixed active users. Use 20 teams, 500 projects, 50,000 tasks, 250,000 comments and a 5,000-task board." was "P". |
| Page and board response | C (DEC-11, DEC-31.1): At least 95% of representative page loads complete within two seconds on the agreed LAN/VPN connection at the representative workload in this table. These page loads are project-list, task-detail, initial board, search and My tasks loads. Measure browser-visible results, including an export running. The test mix must also include portfolio dashboard and on-screen report loads, against the same two-second target. It must include custom-field sorts and range filters, deep pages, skewed data and dense custom fields. Record browser latency, database query plans and resource headroom. Add indexes only where measurements show a need. Load tests are in 06-delivery-and-acceptance. (revised 2026-12-02, R-042) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P", and the text said "at the proposed workload". |
| Write response | C (DEC-11, DEC-31.1): At least 95% of ordinary task edits, comments and moves receive saved acknowledgement within one second. Show pending/failure states. Do separate tests for Okta sign-in and asynchronous exports. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P". |
| Live update delivery | C (DEC-17, RT-01): Changes appear for other users who view the same board, task detail or project page within about one second. C (live-update metric, DEC-37.3): At least 95% of changes reach other connected viewers of the same board, task detail or project page within about one second. Measure from the saved acknowledgement to the visible update in the other viewer's browser. Use the representative workload in this table. This target makes RT-01 measurable (refer to 01-work-management, RT-01). (added 2026-12-02, DEC-17) C (live-update metric, DEC-37.3): This row is the only pass criterion for live delivery. The pass value is the 95th percentile, at most one second. The start is the saved acknowledgement in the acting browser. The end is the visible update in the other browser. The sample mix includes changes on project boards, team boards, task detail and project pages, and changes that affect two boards. Run it with an export running and with client reconnects. Every change that must appear is in the sample. A change that never appears counts as a miss of more than one second. The interval for each change runs from the saved acknowledgement to the paint in the other browser. A paint before the saved acknowledgement counts as 0 ms. A delayed save does not shorten the interval. C (DEC-11, the write response row in this table): The write response target in this table measures the save itself. (revised 2026-12-02, N-011) Superseded (N-011): "A late saved acknowledgement does not shorten the measured time." (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker of "The write response target in this table measures the save itself." was "P". C (live-update metric, DEC-37.3): Component timings, such as commit to send, are diagnostics only (section 5.2). (revised 2026-12-02, R-041) The approver confirmed the DEC-31.4 scope, so the P parts of this row are C (DEC-37.3). (revised 2026-12-04, DEC-31) (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of "At least 95% of changes reach …", "This row is the only pass criterion for live delivery. …" and "Component timings, such as commit to send, are diagnostics only (section 5.2)." was "P". The last sentence read "The P parts of this row stay P until the approver confirms the DEC-31.4 scope." |
| Service availability | C (DEC-11, DEC-31.1): 99.5% per actual monthly support calendar, on one VM. The single-VM tradeoff is accepted. O: Service owner approves maintenance treatment/exclusions. C (OPS-01 by DEC-11): A full four-hour RTO recovery can meet recovery requirements but miss this objective. OPS-01 separates the measurements. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "P: 99.5% per actual monthly support calendar. O: Service owner approves maintenance treatment/exclusions and the single-VM tradeoff." |
| Recovery point objective | C: At most 24 elapsed hours of lost updates. P: Maintain a restorable recovery point no more than 24 hours old, allowing for export/transfer time. Monitor recovery-point age continuously through weekends/holidays and alert before the recovery-point age exceeds the target. C (DEC-31.5): the central database service provides the backups and point-in-time recovery. Open item OI-11 records the evidence that it meets this target. (revised 2026-12-02, DEC-31.5) |
| Recovery time objective | C: Restore usable service within four hours, counted only inside the support window in this section. Pause counting outside it. Include infrastructure, configuration, data, access reconciliation and verification. P: Start the clock when failure is detected. O: Confirm incident-clock rules. |
| Retention proposals | C (DEC-11, DEC-28.5, DEC-31.1): Backups 30 days. Operational logs 30 days. Security/access-administration logs 90 days, held off-host (OPS-03, section 7.2) (revised 2026-12-02, R-012). Retain business records and protected business revisions without automatic deletion initially. Notifications: 90 days. Temporary exports: 60 minutes. O: Information owner approves retention by data class. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P", and the text said "Notifications: proposed 90 days". |

DEC-15 and DEC-17 do not change the two-second page target and the one-second write target.

C (DEC-55.8): The edit wait of a CF-10 job on a large field is an accepted deviation from the write response target in the table. A conversion or an option removal is a rare administrator action. On 50,000 tasks (FIX-02), an edit of an affected task waits up to about 5.7 seconds for the commit of the job (packet 114). The task page shows "Waiting for the worker" or "Applying the change", and the edit controls of the field are inactive (packet 117). Every other task edit keeps the one-second target. 07-decision-register, DEC-55.8, gives the measurements. (added 2026-12-25, DEC-55.8)

### 5.1 Backup and restore implementation

C (DEC-31.5): the central database service provides the database backups, point-in-time recovery and database restore. The development team does not run database backups. Open item OI-11 records the evidence that the central service meets the confirmed RPO and RTO. This evidence includes a restore-test record before the pilot. (revised 2026-12-02, DEC-31.5)

Superseded by DEC-31.5: "P: Use an organisational backup service or, for this small database, PostgreSQL logical exports with reconstruction roles/configuration. Copy backups off-host to protected storage. Encrypt them as policy requires. Validate the schedule against the confirmed 24-hour RPO. Daily execution alone is no guarantee. A live database-directory copy is not an adequate default backup. [15, 22]"

Superseded by DEC-31.5: "P: ARCHITECTURE.md proposes continuous archiving (pgBackRest with WAL archiving) as an alternative implementation. It exceeds the confirmed RPO. The selection belongs to the architecture." (added 2026-12-02) (revised 2026-12-02, DEC-31.5)

P: Rehearse a clean restore before launch and quarterly. Do a check of business records and the recoverable data timestamp against the confirmed RPO. C (DEC-28.5, SES-01 by DEC-09): Before reopening, invalidate restored sessions, reconcile later suspensions/roles/project/team grants and require fresh Okta sign-in. Include this work in the four-business-hour RTO. C (DEC-28.5, DEC-29.6): OPS-03 (section 7.2) defines the reconciliation and the display-ID sequence advance. P: Each rehearsal must include access removals made after the backup. (revised 2026-12-02, R-012, R-033) (revised 2026-12-04, DEC-31) Superseded by DEC-31: "P: … Before reopening, invalidate restored sessions, reconcile later suspensions/roles/project/team grants and require fresh Okta sign-in. Include this work in the four-business-hour RTO. P: OPS-03 (section 7.2) defines the reconciliation and the display-ID sequence advance. …"

### 5.2 Monitoring and capacity review

C: The development team owns monitoring and recovery. P: Monitor service health, errors, disk, certificates and backups. Record annual excluded dates in the operating runbook, using Europe/London local time. Review growth and response times after the pilot. Paginate views and preserve complete counts.

P: Also monitor the live-update service and its delivery time against the live update delivery target in section 5. (added 2026-12-02, DEC-17) P: Server-side monitoring records component timings, such as commit to send. These timings help diagnosis. The browser-visible measure in the live update delivery row stays the only pass criterion. (revised 2026-12-02, R-041)

P: Reuse the monitoring that is already available. Extra observability services are deferred from the first release (refer to ARCHITECTURE.md). (added 2026-12-02, R-043)

Verification: AT-30, AT-32 and AT-34 (refer to 06-delivery-and-acceptance).

## 6 Product design quality

UX-01 (C / P) and the validation and loading limits (C / P) are in 01-work-management. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "UX-01 (C) and the proposed validation and loading limits are in 01-work-management."

P: Establish a small reusable design system for typography, spacing, colours, buttons, forms, cards and dialogs. Use clear status labels, project/operational identifiers, readable assignees, useful empty states and explicit saved/error feedback. Review project overview, board and task-detail designs before you build all screens.

### 6.1 Responsive behaviour and accessibility

C (SC-08, KX-09 by DEC-03, DEC-11): Support desktop, tablet and phone layouts. At narrow widths, offer a column selector or grouped task list rather than compressing four columns. On phones, KX-09 applies (refer to 01-work-management). Preserve every core task action. Verify 320 CSS-pixel reflow, common phone/tablet/desktop widths and 200% zoom. Tailwind supports responsive styling, but component design and testing remain application work. [23] (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".

C (DEC-11, DEC-31.1): Target WCAG 2.2 AA. Do tests of keyboard operation, focus, labels, error handling, contrast and screen-reader announcements. Card dragging must have an equivalent "Move to" control. The keyboard and a simple click/tap must both operate this control. Keyboard access alone does not satisfy the separate non-drag pointer requirement. [18, 19] (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".

C (DEC-11, DEC-17, DEC-31.1): Announce live changes to screen-reader users, but do not move focus (refer to 01-work-management, RT-02 and RT-03). Live updates must not interrupt a user while the user types or drags. (added 2026-12-02, DEC-17) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".

### 6.2 Browsers and time display

C (DEC-11, DEC-31.1): Support the current and previous stable desktop Edge, Chrome, Firefox and Safari, plus the current Firefox ESR and current mobile Safari/Chrome. Verify against the actual managed device fleet. Bundle frontend assets with the release and use browser features compatible with the selected framework versions. [10] (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".

P: Store event timestamps in UTC and display them in Europe/London by default, using daylight-saving-aware formatting and an explicit timezone label where useful. C (PR-02, DEC-04, DEC-10): Keep project start/target dates as date-only values. P: Use unambiguous dates, for example 13 Nov 2026. Do tests of daylight-saving boundaries. [20] (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker of "Keep project start/target dates as date-only values." was "P".

Verification: AT-31 and AT-37 (refer to 06-delivery-and-acceptance).

## 7 Hosting, ownership and operating contracts

### 7.1 Hosting and ownership constraints

C: Deploy on Linux using Docker Compose. The development team operates the whole service.

C: The development team owns the application, hosting, monitoring and recovery. C (DEC-31.5): the central database service provides the database, its backups, point-in-time recovery and database restore. (revised 2026-12-02, DEC-31.5) O: Name operators and arrange required host/Docker access.

Superseded by DEC-31.5: "C: The development team owns the application, hosting, monitoring, backups and recovery."

C: Application access is limited to the organisational network or VPN.

C: The development team owns application and hosting operations.

The technical deployment detail (host, processes, HTTPS, storage, release and update procedure) is in ARCHITECTURE.md. C (DEC-11, DEC-31.1): The service runs on a single VM. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "The single VM remains P."

C: The first release runs one API replica. Deploys cause a brief downtime outside working hours. (added 2026-12-02, R-043, DEC-28)

P: Working hours here means the support hours in section 5. Reconsider a second API replica only if the approved availability target needs it. Activity partitioning, Helm and rolling-deploy automation are deferred (refer to ARCHITECTURE.md). (added 2026-12-02, R-043)

Superseded by DEC-15: the specification v1.11 section 14 "Processes" row said "C: Gunicorn and Docker Compose." Docker Compose is retained. Gunicorn is superseded. ARCHITECTURE.md defines the application processes.

Verification: AT-33 and AT-36 (refer to 06-delivery-and-acceptance).

### 7.2 Operating contracts

**OPS-01  C / P.** (revised 2026-12-04, DEC-11, DEC-31.1) Superseded by DEC-31: the marker was "P", and the text said "Proposed 99.5% monthly availability needs explicit service-owner acceptance of the single-VM tradeoff." C (DEC-11, DEC-31.1): Treat monthly availability and recovery time as separate measures. The confirmed four-supported-hour RTO remains. DEC-11 selects 99.5% monthly availability and accepts the single-VM tradeoff. At an illustrative 168 support hours it permits 50.4 minutes outage. Four in-window hours yield approximately 97.62%. Use actual calendar minutes, record misses and agree maintenance treatment. Do not claim that meeting RTO guarantees the availability target.

OPS-01 note: degraded live updates (C / P, added 2026-12-02, R-040) (revised 2026-12-02, DEC-30) (revised 2026-12-04, DEC-31). P: The note has P parts: service readiness, the restart catch-up, the degraded-operation record and the support-calendar treatment of deploy downtime. Only the bullets marked C are C. Superseded by DEC-31: the marker was "P":

- C (DEC-30.2): Live updates use PostgreSQL `LISTEN/NOTIFY` (DEC-30.2). There is no separate live-event service. P: Service readiness depends on PostgreSQL only (refer to ARCHITECTURE.md). Superseded by DEC-31: the marker of the first two sentences was "P".
- C (RT-02 and RT-04 by DEC-31.4): The client shows the live connection as Reconnecting (refer to 01-work-management, RT-02). Notifications change to polling as a fallback (RT-04). Superseded by DEC-31: the marker was "P".
- C (JOB-03 by DEC-08, DEC-29.2): After a worker or API restart, the expiry of overdue export files runs at startup (refer to 06-delivery-and-acceptance, AT-133). P: The other overdue cleanup and the access-change work also run at startup. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet was "P: After a worker or API restart, overdue cleanup and access-change work runs at startup."
- P: Record a live-update outage as degraded operation, separately from service unavailability.
- P: Deploy downtime outside working hours (section 7.1) is outside the support calendar used for availability.

Superseded by DEC-30 (DEC-30.2 drops Redis). The note was titled "degraded operation without Redis". These bullets read:

- "Redis carries only live updates. A Redis failure must not stop the core service."
- "Pages, writes, reports and exports stay available while Redis is down. Service readiness must not depend on Redis (refer to ARCHITECTURE.md)."
- "Background jobs use PostgreSQL. While Redis is down, they continue or fail with a recorded error."
- "After a Redis, worker or API restart, overdue cleanup and access-change work runs at startup."

**OPS-02  C.** (revised 2026-12-04, DEC-09, DEC-31.1, DEC-31.3) Superseded by DEC-31: the marker was "P", and the text said "Name the local-suspension/Okta-unassignment operator and agree a revocation window." and "If the manual workflow cannot meet the approved window, select automation and do tests of it before launch." The requester is the local-suspension/Okta-unassignment operator. The revocation window is one business day. Suspend immediately for urgent departures, then remediate ownership. Leaver handling stays manual. There is no automation (DEC-31.3). Removing only the Okta assignment is not a claim of immediate local-session revocation. The next protected request after local suspension must fail.

OPS-02 automation option. Not adopted (DEC-31.3). (added 2026-12-02, OI-04) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the status was "P, not approved". DEC-31.3 closes OI-04. There is no Okta API service app, and leaver handling stays manual. The text of the option stays as history:

- The manual process in OPS-02 and section 3.1 stays the baseline.
- Use this option only if the manual process cannot meet the approved revocation window.
- A scheduled job reads user status from Okta every hour.
- The job suspends the local profile of each user who is suspended, deactivated or unassigned in Okta.
- The job checks two things separately: the Okta account status, and the effective assignment to this application (direct or through a group). A user with an active Okta account can still be unassigned. (added 2026-12-02, R-013)
- The job must read every page of results. It must also find deprovisioned users, which the default Okta user list omits. (added 2026-12-02, R-013)
- The worst-case delay is the schedule interval plus the job queue delay plus the job run time. The hourly job cannot meet a revocation window shorter than that. (revised 2026-12-02, R-013)
- When a run fails or Okta is unavailable, the manual process is the fallback. The worst case then also includes the time until the operator completes the manual suspension. (added 2026-12-02, R-013)
- Tests must measure the approved revocation window end to end, from the change in Okta to the denied request. (added 2026-12-02, R-013)
- Superseded (R-013): "The worst-case delay is the schedule interval plus job queue delay."
- If a run fails or Okta is unavailable, the job alerts the operator and makes no change from partial results. The manual process applies until a run succeeds. (added 2026-12-02, R-013)
- Local suspension then has its normal effects: sessions and live connections end, and the next protected request fails.
- The job needs an Okta API service app on the org authorization server with `private_key_jwt` client authentication and a read-only user scope. It also needs read-only access to application assignments, and no other permission. (revised 2026-12-02, R-013)
- OI-04 asked whether the Okta licence and identity owner allow this service app. DEC-31.3 closed OI-04. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "Open item OI-04 must confirm that the Okta licence and identity owner allow this service app."
- The job design is in ARCHITECTURE.md.
- Tests must cover direct and group-derived unassignment of a user whose Okta account stays active (refer to 06-delivery-and-acceptance). (added 2026-12-02, R-013)

**OPS-03  C.** Restore reconciliation and display-ID sequence advance. (added 2026-12-02, R-012, R-033, DEC-28) (revised 2026-12-02, R-033, DEC-29) OPS-03 is a scope-note ID of DEC-31.4. The approver confirmed the DEC-31.4 scope, so its former P parts are C (DEC-37.3). The parts that DEC-28, DEC-29 or DEC-09 decide are C. (revised 2026-12-04, DEC-31) (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "C/P", and the text said "Its P parts stay P until the approver confirms the DEC-31.4 scope."

- C: After a restore, the development operational lead replays access-administration events from the off-host security log before reopening. Fresh sign-in is required. (DEC-28)
- C (OPS-03, DEC-37.3): The service copies each access-administration audit event off-host when it occurs. C (DEC-11, DEC-28.5): This is the 90-day security log in section 5. C (OPS-03, DEC-37.3): It is outside the database failure domain. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker of "This is the 90-day security log in section 5." was "P". (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of the first and the last sentence was "P".
- C (DEC-28.5): The replay covers every event after the recovery point. Examples are suspensions, reactivations, role changes, project grants and team memberships. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- C (DEC-28.5): The service stays closed until the replay is complete. C (OPS-03, DEC-37.3): If the log cannot be read, the service does not reopen. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker of "The service stays closed until the replay is complete." was "P". (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of "If the log cannot be read, the service does not reopen." was "P".
- C (DEC-28.5, SES-01 by DEC-09): Delete all restored sessions before reopening (refer to ARCHITECTURE.md, SES-01). Every user then signs in again through Okta. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- C: Every hour, the service writes the current value of each display-ID sequence to the off-host security log. This value is the high-water mark. (revised 2026-12-02, R-033, DEC-29)
- C: Before reopening after a restore, set each display-ID sequence to its last logged high-water mark plus 1,000 (refer to 07-decision-register, DEC-26 and DEC-29, and ARCHITECTURE.md, section 12.5). This prevents the reuse of a display ID that users saw before the failure. (revised 2026-12-02, R-033, DEC-29)
- Superseded by DEC-29: "P: Before reopening, advance each display-ID sequence by 1,000 (see 07-decision-register, DEC-26, and ARCHITECTURE.md)."
- C (OPS-03, DEC-37.3): The operating runbook records each step, who did it and when. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P".
- C (DEC-28.5, the confirmed RTO in section 5): This work counts inside the four-business-hour RTO (section 5). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- Verification: the restore rehearsal (section 5.1) and tests in 06-delivery-and-acceptance, AT-120–AT-139.

**OPS-04  C.** (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P". (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "C / P". Telemetry and log redaction. (added 2026-12-02, R-039) OPS-04 is a scope-note ID of DEC-31.4. The approver confirmed the DEC-31.4 scope, so its former P parts are C (DEC-37.3). The parts that DEC-29.5, DEC-09 (SES-01) or DEC-08 (JOB-03) decide are C. Each bullet has its own marker. (revised 2026-12-06, DEC-37) Superseded by DEC-37: "Its P parts stay P until the approver confirms the DEC-31.4 scope."

- C (OPS-04, DEC-37.3): Logs, traces and error reports record only allowlisted fields. Every other field is dropped. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P".
- C (OPS-04, DEC-37.3): This rule applies to reverse-proxy access logs, application logs, tracing and error reporting, including error breadcrumbs. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P".
- C (OPS-04, DEC-37.3): Record the request path without the query string. Board and report filters in URLs can contain protected values. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P".
- C (OPS-04, DEC-37.3): Never record the OIDC callback query string. It carries the authorization code and state. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P".
- C (SES-01 by DEC-09, ARCHITECTURE.md, section 4.3, items 1 and 10): Never record CSRF tokens or the session cookie, which carries only the session token. C (OPS-04, DEC-37.3): Never record request or response bodies, other cookies or authorization headers. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "Never record request or response bodies, cookies, authorization headers or CSRF tokens." (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of "Never record request or response bodies, other cookies or authorization headers." was "P".
- C (DEC-29.5, JOB-03 by DEC-08): The browser and proxies must not store responses with authenticated data. They use `Cache-Control: no-store` (DEC-29). The client clears its stored data on sign-out or account switch (refer to 03-access-control, AC-29). JOB-03 (refer to ARCHITECTURE.md) applies to export downloads. (revised 2026-12-02, N-017, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".
- C (OPS-04, DEC-37.3): Tests send synthetic sensitive values through the configured proxy and telemetry sinks. The recorded output must not contain any of these values (refer to 06-delivery-and-acceptance). (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P".

## Changes from specification v1.11

### Content moved here

| Content in this document | Source in specification v1.11 |
|---|---|
| AU-01–AU-03, sign-in sequence, administration and account changes, session end and offboarding | §6 |
| Proposed quality requirements | §12 (the AT-25–AT-30 table and GATE-I2 went to 06-delivery-and-acceptance) |
| Hosting and ownership constraints (C statements only) | §14 (technical rows and deliverables went to ARCHITECTURE.md) |
| Okta configuration, logout and offboarding | §15 |
| Operating targets, backup and restore, monitoring | §16 |
| Design system, responsive behaviour, accessibility, browsers and time display | §17 (UX-01 and the validation limits went to 01-work-management) |
| SES-01 policy level | §36 (implementation detail went to ARCHITECTURE.md) |
| OPS-01, OPS-02 | §36 |

### Requirements revised or added

| Item | Change | Decision |
|---|---|---|
| Sign-in sequence, ID-01 bullet | Removed the library-specific reference [26]. ID-01 now lives in ARCHITECTURE.md. Library choice belongs to the architecture | DEC-15 |
| Sign-in sequence, first bullet | Added that the library choice belongs to ARCHITECTURE.md | DEC-15 |
| Administration and account changes | Added: suspension closes live-update connections | DEC-17 |
| Okta table, application session row | "SES-01 two-clock middleware" replaced by "SES-01 two-clock rule". Added live-update traffic as non-activity | DEC-15, DEC-17 |
| Okta table, redirect addresses row | Added that the callback path follows ARCHITECTURE.md | DEC-15 |
| SES-01 | Split: policy here, implementation in ARCHITECTURE.md. Added RT-05 reference, client request classification and closure of live connections. Removed Django-specific source [31] | DEC-15, DEC-17 |
| Operating targets, live update delivery | New P target: 95% of live updates within about one second | DEC-17 |
| Backup and restore | Added reference to the architecture's continuous-archiving option | Brief reconciliation (recovery) |
| Monitoring | Added live-update monitoring | DEC-17 |
| Accessibility | Added screen-reader announcement of live changes | DEC-17 |
| Hosting constraints | Recorded Gunicorn as superseded. Docker Compose on Linux retained | DEC-15 |
| OPS-02 automation option | New P option (hourly Okta status check), not approved | OI-04 |
| Cross-references | "Section N" references replaced by document and ID references | — |
| Version line | Version 0.3, revised for DEC-15–DEC-28 and the independent review | DEC-28 |
| Related material | Added DEC-28 and the AT-120–AT-139 test range | R-012, R-039, DEC-28 |
| Proposed quality requirements, logging bullet | Added pointers to the off-host security log (OPS-03) and to OPS-04 | R-012, R-039 |
| SES-01 | Added: the idle clock is not proof of presence, background routes ignore the marker, 30-second tolerance for approval, shared clocks across tabs, test cases | R-035 |
| Operating targets, page and board response | Test mix now includes dashboards, on-screen reports, custom-field sorts and range filters, deep pages and skewed data | R-042 |
| Operating targets, live update delivery | One browser-visible pass criterion: start, end, p95, sample mix and treatment of misses | R-041 |
| Operating targets, retention | Security log held off-host | R-012 |
| Backup and restore | Restore refers to OPS-03. Rehearsal includes access removals after the backup | R-012, R-033 |
| Monitoring | Component timings are diagnostics only. Reuse available monitoring. Extra observability services deferred | R-041, R-043 |
| Hosting constraints | C: one API replica, brief deploy downtime outside working hours. P: partitioning, Helm and rolling-deploy automation deferred | R-043, DEC-28 |
| OPS-01 | Added note on degraded operation without Redis | R-040 |
| OPS-02 automation option | Separate checks of account status and app assignment, paging, worst-case delay, failure handling, least privilege, tests | R-013 |
| OPS-03 | New: restore reconciliation from the off-host security log (C) and display-ID sequence advance by 1,000 (P) | R-012, R-033, DEC-28 |
| OPS-04 | New P: telemetry and log redaction | R-039 |
| Version line | Version 0.4, revised for DEC-15–DEC-29, the independent review and its re-check | DEC-29 |
| Related material | Added DEC-29 | DEC-29 |
| Administration and account changes | Initial administrator only by operator command, not deployment configuration | R-036 |
| Okta table, redirect addresses row | Callback matches ARCHITECTURE.md (`/auth/callback`). Signed-out return address refers to the architecture | R-037 |
| SES-01 | Idle tolerance has one sign: a session can end up to 30 seconds late, never early | N-010 |
| Operating targets, live update delivery | Interval runs from saved acknowledgement to paint. Paint before acknowledgement counts as 0 ms. A delayed save does not shorten the interval | N-011 |
| OPS-02 automation option | Worst case includes job run time and the manual fallback. End-to-end test of the approved window | R-013 |
| OPS-03 | C: hourly display-ID high-water mark in the off-host security log. After a restore, each sequence is set to the last mark plus 1,000. P: This margin assumes that fewer than 1,000 display IDs of one type are issued in one hour. Monitoring alerts if the hourly issue count is more than 500. Replaces the plain 1,000 advance | R-033, DEC-29 |
| OPS-04 | `Cache-Control: no-store` on authenticated responses. Pointer to the AC-29 client purge | N-017, DEC-29 |
| Version line | Version 0.5, revised for DEC-15–DEC-30, the independent review and its re-check | DEC-30 |
| Related material | Added DEC-30 | DEC-30 |
| OPS-01 note | Redis removed. Live updates use PostgreSQL `LISTEN/NOTIFY`. Readiness depends on PostgreSQL only. Start-up catch-up after a worker or API restart kept. Old text kept in a "Superseded by DEC-30" note | DEC-30.2 |
| Version line | Version 0.6, revised for DEC-15–DEC-31 | DEC-31 |
| Section 2 quality bullet, section 5 introduction, RPO row, section 5.1, section 7.1 | The central database service provides the database backups, point-in-time recovery and restore. Old text kept in "Superseded by DEC-31.5" notes. OI-11 holds the evidence | DEC-31.5 |
| Sections 1–7 (DEC-31 marker part 5 of 7) | SES-01, OPS-02 and the parts that a selected DEC decides change from P to C. OPS-01 is C / P, because its note keeps P parts. The OPS-02 automation option is not adopted. OPS-03, OPS-04 and the live-update metric keep their P parts (DEC-31.4 scope note). Old text kept in "Superseded by DEC-31" notes | DEC-09, DEC-11, DEC-14, DEC-28, DEC-29, DEC-31 |
| Sections 1.3, 2 and 5 (DEC-31 consistency pass, after parts 1–7) | Section 1.3: the identity and deployment settings have C, P and O parts, not "proposed" settings. Section 2: its status line names its O part. Live update delivery row: the write response sentence is C (DEC-11), as in 06 AT-130. OPS-01 note: the restart expiry of export files is C (DEC-29.2), as in 06 AT-133. Old text kept in "Superseded by DEC-31" notes | DEC-09, DEC-11, DEC-31 |
| Sections 2, 5 and 7.2 (DEC-37, 2026-12-06) | The approver confirmed the DEC-31.4 scope note. OPS-03 and OPS-04 change from C / P to C. Each of their P bullets and sentences is C. The live-update metric in the live update delivery row is C, with its pass criterion and the diagnostics sentence. The section 2 and section 5 status lines name it as C. The OPS-04 pointer in section 2 is C. Resources and the definition of an active concurrent user stay P. Old text kept in "Superseded by DEC-37" notes | DEC-37.3 |
| Section 5 (DEC-55, 2026-12-25) | A C (DEC-55.8) note after the table. The edit wait of a CF-10 job on a large field is an accepted deviation from the write response target. The write response row does not change. No marker changes | DEC-55.8 |

### STE-based (advisory) language pass, 2026-12-02

This pass changes the language form only. It does not change scope, conditions, numbers, actors, IDs or status markers.

- Level: STE-based (advisory). This document is not STE-compliant.
- Mode: `ste_check.py --mode descriptive` with the shared `--tn` list. The imperative requirement sentences (for example the sign-in sequence steps) were also examined by hand against the 20-word procedural limit.
- Checker counts before the pass: 36 errors, 91 review findings.
- Checker counts after the pass: 1 error, 62 review findings.
- The remaining error is a checker artefact. The checker joins the citation "[4]" in section 1.3 to the next sentence. Each of the two sentences has 14 words or fewer.
- Accepted review findings:
  - Descriptive passive voice where the actor is the service or is not stated. Most of these are in C text (AU-02, section 3, section 7.1, OPS-03).
  - "-ing" words that are nouns or parts of terms: operating targets, hosting, monitoring, reopening, working hours, dragging, setting.
  - "test mix" (noun) and "help" (verb) in their approved part of speech.
  - Paragraphs with more than six sentences in sections 5.1 and 5.2 and in OPS-01. Each holds one ID or status-marked statement, so a split can separate text from its marker.
- Kept technical words (TN/TV), in addition to the shared list:
  - identity and security: SSO, MFA, PKCE, CSRF, ID token, issuer, nonce, scope, callback
  - operations: back up (computer TV), LAN, ESR, UTC, WAL, telemetry, redaction, allowlisted, reverse proxy, breadcrumbs, high-water mark
  - products: pgBackRest, Gunicorn, Helm
  - live updates (RT-01–RT-05): live update, heartbeat, polling, reconnect
- Deliberate deviations:
  - British spelling is kept (organisation, behaviour, colours, licence, synchronisation). This is the requester's house style.
  - "Okta logout" (the Okta feature name) and the heading "3.1 Logout and offboarding" are kept, because the heading is cross-referenced. "local logout" in section 1.3 is now "local sign-out".
  - Cross-references "see X" are now "refer to X" in all text except quoted superseded text.
  - Two revision markers contained a semicolon (Retention proposals row, OPS-03 heading line). Each is now two adjacent markers with the same words.
  - Quoted superseded text is not changed.
- Modal mapping:
  - "a subsequent sign-in may use existing SSO" (possibility) became "can possibly use".
  - "No value may appear in the recorded output" (prohibition) became "The recorded output must not contain any of these values".
  - "Every change that should appear is in the sample" became "must appear". Uncertain: refer to the next item.
- Modal that the requester must examine: in the live update delivery row, "should appear" was read as "the other browser is required to show the change". If the intended meaning is different, change "must appear" back.

C statements changed (form only, for re-confirmation):

| ID | Before | After |
|---|---|---|
| Section 3, introduction (C) | The settings below are proposed implementation details. | The settings in the table that follows are proposed implementation details. |
| Section 3 table, Assignments and environments (C) | Contributor access is assigned locally by administrators; app assignment does not grant it. | Administrators assign Contributor access locally. App assignment does not grant it. |
| Section 5 table, Recovery time objective (C) | Restore usable service within four hours counted only inside the support window above; pause counting outside it. | Restore usable service within four hours, counted only inside the support window in this section. Pause counting outside it. |
| OPS-03, high-water-mark bullet (C) | … plus 1,000 (see 07-decision-register, DEC-26 and DEC-29, and ARCHITECTURE.md, section 12.5) … | … plus 1,000 (refer to 07-decision-register, DEC-26 and DEC-29, and ARCHITECTURE.md, section 12.5) … |
