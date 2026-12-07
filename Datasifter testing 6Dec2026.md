No file was actually saved to your computer or drive—the previous response only mentioned a file generator without creating a downloadable file in this session.

You can copy the Markdown below and save it directly as **`datasifter_backlog.md`** in your repository:

```markdown
# DataSifter Development Backlog

## Copilot Execution Guardrails (System / Repo Context)

Before starting any task, apply these architectural rules across the codebase:

* **One Task per Prompt / PR:** Complete and verify one task ID at a time before moving to the next, strictly following sequential order in Phases 2–5.
* **Separation of Concerns:** Keep all LDAP/AD protocol logic (connections, filter escaping, LDIF generation, error parsing, LDAPS checks) in a dedicated directory service layer, isolated from the UI and AI prompt orchestration.
* **Dynamic Schema Detection:** Detect directory type (`Active Directory` vs. `Standard LDAP`) from the active profile or RootDSE rather than hardcoding AD-only attributes (`sAMAccountName`, `unicodePwd`) across all connections.

---

## Execution Strategy Overview

| Phase | Mode | Scope | Reason |
| :--- | :--- | :--- | :--- |
| **Phase 1: UI & Profile Polish** | **Batchable / Parallel** | Status bar, profile label truncation, active badge, wizard layout & connection options | Isolated UI and profile schema fields with low risk of merge conflicts. |
| **Phase 2: Profile Connection & Safety Modes** | **Sequential (1 at a time)** | Post-save auto-connect prompt + Read-Only profile enforcement | Modifies profile persistence schema and connection lifecycle hooks. |
| **Phase 3: Search, Base DN & Scope Engine** | **Sequential (1 at a time)** | Default Base DN enforcement, `base`/`one`/`sub` scope picker, filter escaping, object counting, paging | Core query pipeline changes; must be stable before building CRUD workflows on top of it. |
| **Phase 4: Directory CRUD, AI Guardrails & Account Ops** | **Sequential (1 at a time)** | Users, Groups, OUs, LDIF dry-run preview, multi-value updates, Password/Lockout ops, Move/Rename, LDAPS checks | Heavy LDAP/AD protocol logic and safety gates; implementing one step at a time prevents regressions. |
| **Phase 5: Audit Logging, Export & In-App Help** | **Sequential (1 at a time)** | Result export, local write audit log, and contextual in-app help documentation | Depends on final UI labels, button names, and supported workflows from Phases 1–4. |

---

## Phase 1: UI & Connection Profile Polish
*These tasks touch isolated UI elements and profile configuration fields. They can be assigned together or in any order.*

* **Task 1.1 — Status Bar Updates**
  * **Objective:** Update the DataSifter main status bar to display the currently connected directory profile name, `[Read-Only]` badge (when applicable), and the active AI model.
  * **Acceptance Criteria:** Status bar dynamically updates on profile connect/disconnect and whenever the active AI model changes; shows a clear fallback (e.g., `Disconnected`) when no profile is active.
* **Task 1.2 — Full Profile Name Visibility**
  * **Objective:** Fix text truncation/eliding in the main UI where the active directory profile name is displayed.
  * **Acceptance Criteria:** Long profile names render completely without cutoff across standard window widths (adjust layout stretch factors, minimum widths, or wrapping/tooltip fallback as needed).
* **Task 1.3 — Active Profile Indicator in Saved Profiles List**
  * **Objective:** Visually distinguish the currently connected profile in the saved profiles list/dropdown.
  * **Acceptance Criteria:** The active profile displays a clear indicator (e.g., `[Active]` tag, bold text, or status icon) that updates immediately upon switching connections.
* **Task 1.4 — Connection Wizard "Test" Button & Advanced Connection Options**
  * **Objective:** Add a **Test Connection** button directly above the **Cancel** button in the New Directory Connection wizard, along with LDAPS certificate and referral settings.
  * **Acceptance Criteria:**
    1. Clicking **Test** validates bind credentials and server reachability without closing the wizard, displaying clear success or raw LDAP/AD bind failure feedback.
    2. Profile wizard includes **SSL/TLS Certificate Validation** options: `Verify SSL Certificate (Default)`, `Custom CA Cert Path`, or `Allow Self-Signed / Ignore Cert Errors (with warning)`.
    3. Profile wizard includes a **Chase LDAP Referrals** toggle defaulting to **Off** (to prevent timeouts on root AD domain searches such as `DC=example,DC=com`).

---

## Phase 2: Profile Save, Auto-Connect & Read-Only Mode
*Execute **one task at a time** in order after Phase 1.*

* **Task 2.1 — Post-Save Auto-Connect Prompt & Default Preference (Step 1)**
  * **Objective:** After adding or editing a connection profile, prompt the user to connect automatically, and add a setting to make this behavior the default.
  * **Acceptance Criteria:**
    1. Saving a new or edited profile triggers a confirmation dialog (`Connect to this profile now?`) with a `"Remember my choice / Always do this"` option.
    2. Application settings store and expose this preference (`Ask`, `Always Connect`, `Never Connect`) so users can change it later.
* **Task 2.2 — Read-Only Connection Profile Mode (Step 2)**
  * **Objective:** Add a `"Read-Only Mode"` toggle to connection profiles to protect production directories.
  * **Acceptance Criteria:**
    1. When connected to a Read-Only profile, all create, modify, delete, password, and move/rename actions are blocked at the service layer (not just hidden in the UI).
    2. The status bar and connection header clearly display `[Read-Only]`.

---

## Phase 3: Query Pipeline, Base DN, Escaping & Object Counting
*Execute **one task at a time** in order, as each builds on the query execution layer.*

* **Task 3.1 — Enforce Profile Base DN (`startingPoint`) with Override Option (Step 1)**
  * **Objective:** Default all directory queries to start from the `startingPoint` / Base DN defined in the active profile, while allowing the user to confirm or temporarily override the Base DN before executing a query.
  * **Acceptance Criteria:** Every search/query pre-populates the profile's Base DN; user can accept it or edit it for the current operation without mutating the saved profile.
* **Task 3.2 — Search Scope Selector (`base`, `one`, `sub`) & Inline Scope Help (Step 2)**
  * **Objective:** Add an explicit scope check (`base`, `one`, `sub`) to search and count workflows, paired with an inline help trigger explaining each scope.
  * **Acceptance Criteria:** Users can choose `base` (target object only), `one` (immediate children), or `sub` (full subtree); clicking the inline `?` / `Explain Scopes` option displays concise definitions and examples.
* **Task 3.3 — LDAP Filter Validation & Special Character Escaping (Step 3)**
  * **Objective:** Sanitize and validate user- and AI-generated search filters before sending them to the server.
  * **Acceptance Criteria:** Special characters (`*`, `(`, `)`, `\`, `NUL`) in user inputs are escaped per RFC 4515 unless explicitly intended as wildcards; malformed filter syntax returns a clear pre-flight error rather than a crash.
* **Task 3.4 — Directory Object Counter & Paging Support (Step 4)**
  * **Objective:** Implement object counting starting from the active Base DN using the selected scope (`base`/`one`/`sub`), ensuring LDAP paged results are handled automatically.
  * **Acceptance Criteria:** Accurate counts return even when directory size exceeds AD's default 1,000-object `MaxPageSize` limit; scope selection applies identically to both count and search operations.

---

## Phase 4: AD / LDAP Object Management, AI Guardrails & Operations
*Execute **one task at a time** in order. Implement read/binary formatting first, add the AI dry-run safety gate before write operations, and implement one object/operation workflow at a time.*

* **Task 4.1 — User Read / Wildcard Search, Operational & Binary Attributes (Step 1)**
  * **Objective:** Support displaying single or multiple users via wildcard filters (e.g., `cn=j*`, `sAMAccountName=smith*`), including a toggle to fetch operational/system attributes (`whenCreated`, `lastLogonTimestamp`, `memberOf`, `+`) and safe formatting for binary values.
  * **Acceptance Criteria:**
    1. Wildcard searches return formatted user attributes; read-only/system attributes (`objectGUID`, `objectSid`, `distinguishedName`) are clearly marked non-editable.
    2. Binary attributes (`objectGUID`, `objectSid`, `thumbnailPhoto`, `userCertificate`) convert to readable UUID/SID strings or safely masked binary placeholders without UTF-8 decode crashes.
* **Task 4.2 — AI Write-Operation Dry-Run / LDIF Preview Gate (Step 2)**
  * **Objective:** Require a structured preview before executing any AI-generated `Create`, `Update`, `Move`, or `Delete` command.
  * **Acceptance Criteria:** Write actions never execute silently from an AI prompt; the UI displays the exact target DN, LDAP operation type, and attribute payload (`LDIF` or key-value diff) for explicit user confirmation.
* **Task 4.3 — User Creation with AD vs. Standard LDAP Schema Guidance (Step 3)**
  * **Objective:** Implement user creation that enforces required attributes based on directory type (Active Directory vs. standard RFC/OpenLDAP).
  * **Acceptance Criteria:**
    * **AD mode:** Prompts/validates `cn`, `sAMAccountName`, `userPrincipalName`, and target OU/Base DN.
    * **Standard LDAP mode:** Prompts/validates `cn`, `sn`, `uid`, and `objectClass` (`inetOrgPerson` / `posixAccount`).
* **Task 4.4 — User Updates, Multi-Valued Attributes & Structured Error Surfacing (Step 4)**
  * **Objective:** Implement user attribute modification supporting multi-valued operations, guided error assistance, and raw error passthrough.
  * **Acceptance Criteria:**
    1. Multi-valued attributes (`proxyAddresses`, `member`, `description`, `objectClass`) distinguish between **Add value**, **Remove specific value**, and **Replace all values** so editing one entry does not overwrite existing entries.
    2. Common errors (`CONSTRAINT_VIOLATION`, `INSUFF_ACCESS_RIGHTS`, `OBJECT_CLASS_VIOLATION`) display plain-English remediation hints; any unhandled error surfaces the **exact raw LDAP/AD error code and diagnostic message** verbatim.
* **Task 4.5 — User Deletion with Session/Persistent Confirmation & Bypass Reset (Step 5)**
  * **Objective:** Implement user deletion with a confirmation dialog containing a `"Do not ask again"` bypass checkbox.
  * **Acceptance Criteria:** Deletion prompts by default; checking the bypass option suppresses subsequent deletion prompts for the **current session** (safe default) or per user setting, with a visible `"Reset Confirmation Prompts"` button in Settings.
* **Task 4.6 — Account State & Password Operations with LDAPS Enforcement (Step 6)**
  * **Objective:** Add workflows for enabling/disabling accounts (`userAccountControl` / `nsAccountLock`), unlocking locked accounts (`lockoutTime = 0`), and resetting passwords (`unicodePwd` / `userPassword` + force change at next logon via `pwdLastSet = 0`).
  * **Acceptance Criteria:** Password reset actions verify whether the active connection uses **LDAPS (636)** or **StartTLS**; if running over plaintext LDAP (389), block or warn before execution with an explanation of AD's `WILL_NOT_PERFORM` restriction.
* **Task 4.7 — Groups, OUs, Membership & Move/Rename (`Modify DN`) (Step 7)**
  * **Objective:** Extend **Show / Create / Update / Delete** workflows to Groups, Organizational Units (OUs), and generic directory objects, plus group membership management and object move/rename.
  * **Acceptance Criteria:**
    * **Groups:** Prompts for group type/scope (e.g., Security vs. Distribution; Global, Domain Local, Universal) when creating in AD; supports adding/removing `member` / `uniqueMember` entries.
    * **OUs & Containers:** Supports CRUD operations and surfaces a clear warning/confirmation if deleting a non-empty container (`NOT_ALLOWED_ON_NON_LEAF`).
    * **Move / Rename:** Supports `moddn` / `modrdn` to rename an object's RDN or move it between OUs.

---

## Phase 5: Export, Audit Logging & In-App Help System
*Execute **one task at a time** in order, once all UI labels and directory behaviors from Phases 1–4 are finalized.*

* **Task 5.1 — Query Results Export (`CSV` / `JSON` / `LDIF`) (Step 1)**
  * **Objective:** Allow users to export displayed search results to `CSV`, `JSON`, or `LDIF` files.
  * **Acceptance Criteria:** Export respects currently visible/fetched attributes (including operational attributes if toggled) and cleanly formats multi-valued and converted binary (`objectGUID`/`objectSid`) fields.
* **Task 5.2 — Local Write-Operation Audit Log (Step 2)**
  * **Objective:** Maintain a local timestamped audit log of all executed directory write operations.
  * **Acceptance Criteria:** Every `Create`, `Update`, `Password Reset`, `Move/Rename`, and `Delete` action logs timestamp, active profile, target DN, operation type, before/after attribute diff (redacting passwords), and success/error outcome.
* **Task 5.3 — Comprehensive In-App Help Guide (Step 3 — Run Last)**
  * **Objective:** Build an accessible Help viewer inside DataSifter documenting system workflows, directory rules, and examples.
  * **Acceptance Criteria:** Help content includes searchable/navigable sections covering:
    1. **Core CRUD Walkthroughs:** Searching with wildcards, previewing LDIF diffs, creating, updating (single vs. multi-valued attributes), moving/renaming, and deleting Users, Groups, OUs, and generic objects.
    2. **Search Scopes & Filters Explained:** Clear comparison of `base`, `one`, and `sub` searches/counts, paging behavior, and wildcard/escaping rules.
    3. **LDAPS / TLS & Connection Security:** Explicit list of operations requiring encrypted connections (password resets, sensitive writes), SSL certificate options, Read-Only mode, and referral settings.
    4. **AD vs. Standard LDAP Differences:** Required attributes, group types, account lock/enable flags, and read-only/binary system attributes.
    5. **Troubleshooting & Error Reference:** How to read surfaced LDAP/AD diagnostic messages and common pitfalls (non-leaf deletes, `Modify DN` vs. `Modify`, `WILL_NOT_PERFORM`).

```