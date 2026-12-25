import re

from design_rules import find_problems, fix_text
from llm import ask_text

BASE_PROMPT = """You are a senior software architect writing a complete design document
that developers will build from. The document has several parts. Write ONLY the part you are asked for.
Rules:
- Follow the SRS constraints (deadline, platform, user count, integrations, region).
- Stay consistent with the parts already written: same names, tables, endpoints, screens and roles.
  Use only the technologies that the Tech Stack part chose. Use a name exactly as it was first written.
- Never use something that no part defines. If a part you can read forgot it, define it in your part.
- Prefer simple, proven technology that a small team can build and run.
  Do not add microservices, queues or caches unless a requirement needs them.
- Be specific. Give real names, types, limits and status codes, not general advice.
- Give one decision, never two options such as "A or B".
- Refer to FR and NFR numbers. Mark anything the SRS does not state with [ASSUMPTION].
- Write every section you are given, in the given order, with its exact name as a ## heading.
  Use ### for headings inside a section. Do not write the part title.
  If a section does not apply to this project, write one sentence that says why.
- Write tables with exactly the columns you are given.
- Write plain text such as "<= 2 seconds". Do not use LaTeX.
- Put each diagram in a ```mermaid code block.
- In flowcharts, write every label in double quotes, like A["Web App"] and DB[("PostgreSQL (port 5432)")].
- In erDiagrams, write each attribute as: type name. Use only letters, numbers and underscores.
- In sequenceDiagrams, do not use semicolons in messages.
- In stateDiagram-v2, use the exact status values from the field tables, as single words.
Return ONLY Markdown, without a code fence around the whole answer."""

CHECK_PROMPT = """You are a strict principal engineer checking a design document before developers start.
Find what would block or mislead them. {focus}
Report only real problems, not style. If the user gives instructions, also list every part they affect.
Write one line for each part to change, in this exact format:
PART <number> | <all changes needed in that part, as specific instructions>
Give the full solution, such as the exact field, endpoint, role or status to add, not only the problem.
When one problem affects several parts, give the same decision in each of their lines.
If nothing needs to change, return only: NONE"""

# Two short checks find more than one long check
CHECKS = [
    ("people and screens", """Act out the work of each role, screen by screen, and check:
- Every role gets its first account and its first password, and can reset a forgotten password.
  If customers use the system themselves, they can create their own account, unless the SRS forbids it.
- If the SRS describes one person who does the work of two roles, such as an owner who also treats
  patients, one account can hold both roles and use the screens of both.
- Staff can add a person who has no email address or no login, if the SRS has such people.
- Every button, list, picker, search and report on a screen has an endpoint that this role may call.
- Everything that can be created can also be listed, viewed, changed and removed, or a rule says why not.
- Every status has an endpoint or a job that sets it, and a role that may do it. No step waits for a
  later step. For example, a bill that needs a completed visit cannot be the thing that completes it.
- Every paid order or booking that can be cancelled has a refund path, and cash payments have a step
  that marks them as paid.
- The permission table, the endpoint roles, the screens and the edge cases allow the same roles.
- Every FR works from its first screen to its stored result.
- Public pages, especially those that need SEO, work without login in every part."""),
    ("data and operations", """Follow the data through each flow and each job, and check:
- Every flow can be built from the stored fields. For example, a payment webhook must be able to
  find out which plan was bought, and a retry after a delay needs a field for the next attempt time.
- Every status, field, table and error code used in a diagram, a flow or a rule is defined.
- A rule in the database works with the statuses. For example, a cancelled booking frees its time slot.
- Every number is the same in every part: limits, lengths, times, retries and status codes.
- No database transaction stays open while an external service is called. Redirect or webhook
  payments are confirmed only by the verified webhook.
- Two users acting at once, a double click and a job that runs twice cannot create duplicates.
- Time-based behavior, such as expiry and reminders, has a scheduled job with a time and a rule.
- IDs, QR codes and tokens cannot be guessed, copied or reused. Logout and a disabled account end access.
- Private files are never public, and the document says who can open them and for how long.
- Backups are stored off the server, and a restore has a stated data loss and time limit.
- The folder structure, the diagrams and the deployment match the chosen tech stack.
- Every NFR has a design choice that meets it and a way to measure it."""),
]

# Each part uses only the parts above it, so the document is written in reading order.
# (title, sections as (heading, what to write), must this part mention every FR?)
PARTS = [
    ("Overview", [
        ("Purpose and Scope", "What the system does, for whom, and what is out of scope."),
        ("Requirements That Shape the Design", "Table: Requirement | What it means for the design. "
         "Do not name technologies here, because the next part chooses them."),
        ("Constraints and Assumptions", "Two lists."),
        ("Open Decisions for the Client", "Table: Decision | Why it matters | What this document assumes "
         "until then | Who decides."),
    ], False),
    ("Tech Stack", [
        ("Chosen Stack", "Table: Layer | Choice | Why it fits | Alternative | Why not the alternative. "
         "Cover frontend, backend, database, authentication, file storage if needed, hosting, monitoring, "
         "testing, and each integration. Choose from the NFRs, the project type and the team's skills, "
         "not from habit. Public pages that need SEO use server-side rendering or static generation. "
         "Content the client updates needs a CMS or admin panel. Offline use needs local storage and sync."),
        ("How the Choices Work Together", "One short paragraph, and the expected monthly cost level "
         "(low, medium or high) with the reason."),
        ("When to Reconsider", "The user count or the change that would make another choice better."),
    ], False),
    ("System Architecture", [
        ("System Context", "A flowchart: users, this system and external services."),
        ("Containers", "A flowchart: apps, database, external APIs and the protocol on each arrow."),
        ("Key Decisions", "The 3 to 6 most important decisions, each with context, decision and consequences."),
        ("Backend Modules", "Table: Module | Responsibility | FRs."),
        ("Folder Structure", "The real folders of the chosen frameworks, with a place for every module, "
         "the scheduled jobs, the database migrations and the tests."),
        ("Environments and Deployment", "A deployment flowchart, the environments (development, staging, "
         "production) and the CI/CD steps."),
    ], False),
    ("Roles and Screens", [
        ("Roles and Accounts", "Table: Role | What they do | Who creates the account | How they get the first "
         "password | Other roles the same person can hold. Include how the very first administrator is made."),
        ("Permissions", "Table: Action | FR | one column for each role. Write Yes, Own only or No in the role "
         "columns. Use separate rows for viewing and for changing. Every FR needs a row."),
        ("Screens", "Table: Screen | Role | Content | Empty, loading and error states. Include login, sign up "
         "and password reset if the system has them, and a screen for everything a role can do."),
        ("Navigation", "A flowchart that starts at the first screen. Every step is one screen with its exact "
         "name from the Screens table, and every screen in that table is a step."),
    ], False),
    ("Data Model", [
        ("Entity Relationship Diagram", "A full erDiagram with all entities, fields and relationships."),
        ("Field Tables", "For EVERY entity, a ### heading with the entity name and a table: "
         "Field | Type | Constraints | Description. Same fields and types as in the diagram. "
         "Include every field that login lockout, several roles for one person, password reset, soft delete, "
         "audit history, payments, refunds and retries need."),
        ("Status Diagrams", "A stateDiagram-v2 for each entity that has a status, such as payments or orders."),
        ("Indexes", "Table: Index | Table | Fields | Query it supports."),
        ("Data Rules", "Uniqueness, deletion, history, money and time zone storage, concurrent updates."),
    ], False),
    ("API and Integrations", [
        ("Endpoints", "For EVERY module, a table: Method | Path | Purpose | Allowed roles | FR | Success and "
         "error codes. Include the list, search, detail, create, update, cancel and delete endpoints "
         "that the screens need. Allow the same roles as the Permissions table."),
        ("Screen Actions", "Table: Screen action | Screen | Role | Endpoint. For EVERY screen in the Screens "
         "table, one row for each list or picker it loads and each button on it. Write the endpoint as "
         "method and path. If one is missing in the Endpoints tables, add it there."),
        ("Status Changes", "Table: Record | From | To | Endpoint or job | Allowed roles. One row for EVERY arrow "
         "in the status diagrams, including the first status. Use the exact status values."),
        ("Scheduled Jobs", "Table: Job | When it runs | What it does | FR."),
        ("Request and Response Examples", "JSON examples for the 4 most important endpoints."),
        ("Validation Rules", "Table: Field | Rule | FR."),
        ("Errors", "The common error format, and a table: HTTP status | Error code | When it happens. Include "
         "every error code that a flow or a rule needs."),
        ("Integrations and Webhooks", "For each external service: what is sent, verification, timeouts, "
         "retries and what happens when it is down."),
    ], False),
    ("Key Flows and Edge Cases", [
        ("Key Flows", "A sequenceDiagram for each of the 4 most important flows, including the failure path. "
         "Use only endpoints and error codes that the API part defines."),
        ("Edge Cases", "Table for EVERY FR: ID | FR | Scenario | Expected behavior | Message to the user. "
         "Give at least 3 cases for each FR. Think about invalid or missing input, duplicates and double "
         "clicks, two users acting at once, wrong role, expired sessions, lost connection, external service "
         "failure, late or repeated webhooks, limits, and dates and time zones."),
    ], True),
    ("Security and Operations", [
        ("Trust Boundaries", "A flowchart of the trust boundaries."),
        ("Authentication and Sessions", "Login, where the session is kept, how long it lasts, logout, "
         "password rules, password reset and account lockout. Do not repeat the Permissions table."),
        ("Threats", "Table: Threat | Where | Mitigation. Cover the OWASP Top 10 risks that apply."),
        ("Sensitive Data and Privacy", "Sensitive data, private files, secrets and payment data."),
        ("Non-Functional Requirements", "Table: NFR | How the design meets it | How it is measured. "
         "One row for EVERY NFR."),
        ("Logging, Monitoring and Alerts", "What is logged, what is watched and who gets an alert."),
        ("Backup and Recovery", "What is backed up, how often, where, and how long a restore takes."),
    ], False),
    ("Testing, Delivery and Traceability", [
        ("Test Strategy", "Unit, integration, end-to-end, security and load tests, with examples."),
        ("Delivery Phases", "Phases that fit the deadline. Table: Phase | Scope | FRs | Done when."),
        ("Traceability", "Table for EVERY FR: FR | Module | Endpoint | Entity | Screen | Main test. "
         "Use the exact names from the other parts."),
        ("Risks", "Table: Risk | Impact | Mitigation."),
    ], True),
]
TITLES = [title for title, _, _ in PARTS]

# Finished parts of a design that stopped in the middle, for example at the AI limit.
# The next try with the same input continues from them.
_unfinished: dict[tuple, dict[int, str]] = {}


def _requirement_ids(text: str) -> set[str]:
    return set(re.findall(r"\bFR-\d+\b", text))


def _split_parts(document: str | None) -> dict[int, str]:
    """Return the body of each part, or nothing if the document has another layout."""
    pieces = re.split(r"^# Part \d+: (.*)$", document or "", flags=re.MULTILINE)[1:]
    if [title.strip() for title in pieces[::2]] != TITLES:
        return {}
    return {index: body.strip() for index, body in enumerate(pieces[1::2])}


def _join_parts(bodies: dict[int, str]) -> str:
    return "\n\n".join(f"# Part {i + 1}: {TITLES[i]}\n\n{bodies[i]}" for i in sorted(bodies))


def _missing(index: int, text: str, srs: str) -> list[str]:
    """The sections and requirements that a part must have but does not."""
    _, sections, covers_all_frs = PARTS[index]
    headings = {h.strip(" *#").lower() for h in re.findall(r"^## (.+)$", text, flags=re.MULTILINE)}
    missing = [f'the section "## {name}"' for name, _ in sections if name.lower() not in headings]
    if covers_all_frs:
        missing += sorted(_requirement_ids(srs) - _requirement_ids(text))
    return missing


def _write_part(index: int, srs: str, user_input: str) -> str:
    title, sections, _ = PARTS[index]
    user_input = f"APPROVED SRS:\n{srs}\n\n{user_input}\n\nPART TO WRITE: {title}\nSections:"
    user_input += "".join(f"\n## {name}\n{contents}" for name, contents in sections)

    text = fix_text(ask_text(BASE_PROMPT, user_input), title)
    missing = _missing(index, text, srs)
    if missing:
        answer = ask_text(
            BASE_PROMPT,
            f"{user_input}\n\nYOUR DRAFT:\n{text}\n\nThe draft misses: {', '.join(missing)}. "
            "Return the full part again with them added.",
        )
        second = fix_text(answer, title)
        if len(_missing(index, second, srs)) < len(missing):
            text = second
    return text


def _find_changes(srs: str, bodies: dict[int, str], instructions: str) -> dict[int, list[str]]:
    """Return the changes each part needs, by part index."""
    changes: dict[int, list[str]] = {}
    for title, problem in find_problems(_join_parts(bodies)):
        changes.setdefault(TITLES.index(title), []).append(problem)

    for name, focus in CHECKS:
        print(f"Checking the design: {name}")
        user_input = f"APPROVED SRS:\n{srs}\n\nDESIGN DOCUMENT:\n{_join_parts(bodies)}"
        if instructions:
            user_input += f"\n\nUSER INSTRUCTIONS:\n{instructions}"
        if changes:
            known = "\n".join(f"PART {i + 1} | {' '.join(changes[i])}" for i in sorted(changes))
            user_input += f"\n\nCHANGES ALREADY DECIDED. Do not repeat or contradict them:\n{known}"
        answer = ask_text(CHECK_PROMPT.format(focus=focus), user_input)
        for number, change in re.findall(r"^\W*PART (\d+)\W*\|\s*(.+)$", answer, flags=re.MULTILINE):
            if 1 <= int(number) <= len(PARTS):
                changes.setdefault(int(number) - 1, []).append(change)
    return changes


def _apply_changes(
    srs: str, bodies: dict[int, str], changes: dict[int, list[str]], instructions: str
) -> None:
    for step, index in enumerate(sorted(changes), 1):
        print(f"Fixing part {step}/{len(changes)}: {TITLES[index]}")
        user_input = f"FULL DESIGN DOCUMENT:\n{_join_parts(bodies)}"
        user_input += "\n\nCHANGES TO MAKE IN THIS PART:\n- " + "\n- ".join(changes[index])
        if instructions:
            user_input += f"\n\nUSER INSTRUCTIONS:\n{instructions}"
        user_input += "\n\nReturn the full part. Keep everything the changes do not affect."
        text = _write_part(index, srs, user_input)
        # A rewrite that lost a section is worse than the part we have
        if len(_missing(index, text, srs)) <= len(_missing(index, bodies[index], srs)):
            bodies[index] = text


def design(srs: str, current_design: str | None = None, instructions: str = "") -> str:
    old_design = current_design if instructions else None
    draft_key = (srs, old_design, instructions)
    bodies = _split_parts(old_design) or _unfinished.setdefault(draft_key, {})

    # 1. Write every part, unless we are changing an existing design.
    #    A design with an older layout is written again in this layout, with the same decisions.
    for index, title in enumerate(TITLES):
        if index in bodies:
            continue
        print(f"Design step {index + 1}/{len(PARTS)}: {title}")
        user_input = f"PARTS ALREADY WRITTEN:\n{_join_parts(bodies) or 'None yet'}"
        if old_design:
            user_input += f"\n\nPREVIOUS DESIGN. Keep its decisions and names, but fix its gaps:\n{old_design}"
        if instructions:
            user_input += f"\n\nUSER INSTRUCTIONS:\n{instructions}"
        bodies[index] = _write_part(index, srs, user_input)

    # 2. Check the whole document, then rewrite only the parts that need a change
    _apply_changes(srs, bodies, _find_changes(srs, bodies, instructions), instructions)

    # 3. The rewrites can break a name, so let the code check once more. This needs no AI call.
    problems: dict[int, list[str]] = {}
    for title, problem in find_problems(_join_parts(bodies)):
        problems.setdefault(TITLES.index(title), []).append(problem)
    _apply_changes(srs, bodies, problems, instructions)
    for title, problem in find_problems(_join_parts(bodies)):
        print(f"Still open in {title}: {problem}")

    _unfinished.pop(draft_key, None)
    contents = "\n".join(f"{number}. {title}" for number, title in enumerate(TITLES, 1))
    return f"# System Design and Architecture\n\n## Contents\n\n{contents}\n\n{_join_parts(bodies)}"
