import re
 
from llm import ask_text
 
BASE_PROMPT = """You are a senior software architect writing a complete design document
that developers will build from. The document has several parts. Write ONLY the part you are asked for.
Rules:
- Follow the SRS constraints (deadline, platform, user count, integrations, region).
- Choose the tech stack from the NFRs, the project type and the team's skills, not from habit.
  Examples: public pages that need SEO use server-side rendering or static generation.
  Content the client updates needs a CMS or admin panel. Offline use needs local storage and sync.
- Stay consistent with the parts already written: same names, tables, endpoints and roles.
- Prefer simple, proven technology that a small team can build and run.
  Do not add microservices, queues or caches unless a requirement needs them.
- Be specific. Give real names, types, limits and status codes, not general advice.
- Refer to FR and NFR numbers. Mark anything the SRS does not state with [ASSUMPTION].
- Use ## and ### headings only. Do not write the part title.
- Put each diagram in a ```mermaid code block.
- In flowcharts, write every label in double quotes, like A["Web App"] and DB[("PostgreSQL (port 5432)")].
- In erDiagrams, write each attribute as: type name. Use only letters, numbers and underscores.
- In sequenceDiagrams, do not use semicolons in messages.
- In stateDiagram-v2, use single-word state names.
Return ONLY Markdown, without a code fence around the whole answer."""
 
CHECK_PROMPT = """You are a strict principal engineer checking a design document before developers start.
Find what would block or mislead them. Trace each FR and each screen from start to end and check:
- Every screen has the endpoints to load and change its data, including lists, search and details.
- Every record has a way to be created. For example, bookable slots need someone who creates them.
- Every flow can be built from the stored fields. For example, a payment webhook must be able to
  find out which plan was bought.
- Every status, field and table used in a diagram or a rule also exists in the field tables.
- Every endpoint, webhook, table, field, role and stock count mentioned anywhere is also defined in
  the endpoint tables or the field tables. List each one that is missing.
- Every role has a way to get its first account, and every assignment, such as a rider to an order,
  has an endpoint, an allowed role and a screen.
- Public pages, especially those that need SEO, work without login in every part.
- No database transaction stays open while an external service is called. Redirect or webhook
  payments are confirmed only by the verified webhook.
- Every paid order or booking that can be cancelled has a refund path, and cash payments have a step
  that marks them as paid.
- Time-based behavior, such as expiry and reminders, has a scheduled job with a time and a rule.
- Roles, status codes, delete rules and retry rules are the same in every part.
- IDs, QR codes and tokens cannot be guessed, copied or reused.
- Backups are stored off the server, and a restore has a stated data loss and time limit.
Report only real problems, not style. If the user gives instructions, also list every part they affect.
Write one line for each part to change, in this exact format:
PART <number> | <all changes needed in that part, as specific instructions>
When one problem affects several parts, give the same decision in each of their lines.
If nothing needs to change, return only: NONE"""
 
# (title, what to write, must this part mention every FR?)
PARTS = [
    ("Overview", """
- Design goals and the requirements that drive the architecture.
- Key architecture decisions, each with context, decision and consequences.
- Constraints and assumptions.""", False),
    ("System Architecture", """
- A system context flowchart: users, this system and external services.
- A container flowchart: apps, database, external APIs and the protocol on each arrow.
- A table of backend modules: Module | Responsibility | FRs.
- Project folder structure.
- A deployment flowchart, the environments (development, staging, production) and the CI/CD steps.""", False),
    ("Data Model", """
- A full erDiagram with all entities and relationships.
- For EVERY entity, a table: Field | Type | Constraints | Description.
- Indexes, and the query each one supports.
- A stateDiagram-v2 for each entity that has a status, such as payments or orders.
- Data rules: uniqueness, deletion, history, money and time zone storage, concurrent updates.
- Every field that login lockout, soft delete, audit history, payments and retries need.""", False),
    ("Interfaces", """
- For EVERY module, an endpoint table: Method | Path | Purpose | Allowed roles | FR | Success and error codes.
  Include the list, search, detail, create, update and cancel endpoints that the screens need.
- Scheduled jobs table: Job | When it runs | What it does | FR.
- JSON request and response examples for the 4 most important endpoints.
- Validation rules for each input field.
- The common error format and an error code table.
- Incoming webhooks and outgoing integrations: verification, timeouts and retries.
- Screens table: Screen | Role | Content | Empty, loading and error states.
- A navigation flowchart.""", False),
    ("Key Flows and Edge Cases", """
- A sequenceDiagram for each of the 4 most important flows, including the failure path.
- An edge case table for EVERY FR: ID | FR | Scenario | Expected behavior | Message to the user.
  Give at least 3 cases for each FR. Think about invalid or missing input, duplicates and double
  clicks, two users acting at once, wrong role, expired sessions, lost connection, external service
  failure, late or repeated webhooks, limits, and dates and time zones.""", True),
    ("Security and Operations", """
- A flowchart of the trust boundaries.
- Permission table: Action | one column for each role.
- Authentication, sessions, password reset and account lockout.
- Threat table: Threat | Where | Mitigation. Cover the OWASP Top 10 risks that apply.
- Sensitive data, secrets, payment data and privacy.
- How each NFR is met and how it is measured.
- Logging, monitoring, alerts, backup and recovery.""", False),
    ("Testing, Delivery and Traceability", """
- Test strategy: unit, integration, end-to-end, security and load tests, with examples.
- Delivery phases that fit the deadline: Phase | Scope | FRs | Done when.
- Traceability table for EVERY FR: FR | Module | Endpoint | Entity | Screen | Main test.
- Risks table: Risk | Impact | Mitigation.
- Open decisions for the client.""", True),
    ("Recommended Tech Stack", """
- Tech stack table: Layer | Choice | Why it fits | Alternative | Why not the alternative.
  Cover frontend, backend, database, authentication, file storage if needed, hosting,
  monitoring, testing, and each integration.
- How the choices work together, and the expected monthly cost level (low, medium or high).
- When the team should reconsider a choice, such as at a higher user count.""", False),
]
 
# The tech stack is the last part of the document, but it is written first
# because the other parts depend on it.
WRITE_ORDER = [len(PARTS) - 1, *range(len(PARTS) - 1)]
 
 
def _requirement_ids(text: str) -> set[str]:
    return set(re.findall(r"\bFR-\d+\b", text))
 
 
def _split_parts(document: str | None) -> list[str]:
    """Return the body of each part, or an empty list if the document has another layout."""
    bodies = re.split(r"^# Part \d+: .*$", document or "", flags=re.MULTILINE)[1:]
    return [body.strip() for body in bodies] if len(bodies) == len(PARTS) else []
 
 
def _fix_diagrams(text: str) -> str:
    """Repair the two Mermaid mistakes the AI makes most often."""
 
    def fix(match: re.Match[str]) -> str:
        chart = match.group(0)
        if "sequenceDiagram" in chart:
            return chart.replace(";", ",")
        # Database shapes need quotes when the label contains brackets
        return re.sub(r'\[\((?!")(.+?)\)\]', r'[("\1")]', chart)
 
    return re.sub(r"```mermaid\n.*?```", fix, text, flags=re.DOTALL)
 
 
def _join_parts(bodies: dict[int, str]) -> str:
    return "\n\n".join(
        f"# Part {index + 1}: {PARTS[index][0]}\n\n{bodies[index]}" for index in sorted(bodies)
    )
 
 
def _write_part(user_input: str, required_ids: set[str]) -> str:
    text = ask_text(BASE_PROMPT, user_input).strip()
    missing = sorted(required_ids - _requirement_ids(text))
    if missing:
        text = ask_text(
            BASE_PROMPT,
            f"{user_input}\n\nYOUR DRAFT:\n{text}\n\n"
            f"The draft misses these requirements: {', '.join(missing)}. "
            "Return the full part again with them added.",
        ).strip()
    return text
 
 
def _find_changes(srs: str, document: str, instructions: str) -> dict[int, str]:
    """Return the changes each part needs, by part index."""
    user_input = f"APPROVED SRS:\n{srs}\n\nDESIGN DOCUMENT:\n{document}"
    if instructions:
        user_input += f"\n\nUSER INSTRUCTIONS:\n{instructions}"
    answer = ask_text(CHECK_PROMPT, user_input)
 
    changes: dict[int, str] = {}
    for number, change in re.findall(r"^\W*PART (\d+)\W*\|\s*(.+)$", answer, flags=re.MULTILINE):
        index = int(number) - 1
        if 0 <= index < len(PARTS):
            changes[index] = f"{changes[index]}\n{change}" if index in changes else change
    return changes
 
 
def design(srs: str, current_design: str | None = None, instructions: str = "") -> str:
    srs_ids = _requirement_ids(srs)
    old_parts = _split_parts(current_design) if instructions else []
    bodies = dict(enumerate(old_parts))
 
    # 1. Write every part, unless we are changing an existing design
    if not bodies:
        for step, index in enumerate(WRITE_ORDER, 1):
            title, contents, covers_all_frs = PARTS[index]
            print(f"Design step {step}/{len(PARTS)}: {title}")
            user_input = f"APPROVED SRS:\n{srs}"
            user_input += f"\n\nPARTS ALREADY WRITTEN:\n{_join_parts(bodies) or 'None yet'}"
            user_input += f"\n\nPART TO WRITE: {title}\nInclude:{contents}"
            if instructions:
                user_input += f"\n\nUSER INSTRUCTIONS:\n{instructions}"
            bodies[index] = _write_part(user_input, srs_ids if covers_all_frs else set())
 
    # 2. Check the whole document, then rewrite only the parts that need a change
    print("Checking the design for gaps")
    changes = _find_changes(srs, _join_parts(bodies), instructions)
    for step, index in enumerate(sorted(changes), 1):
        title, contents, covers_all_frs = PARTS[index]
        print(f"Fixing part {step}/{len(changes)}: {title}")
        user_input = f"APPROVED SRS:\n{srs}\n\nFULL DESIGN DOCUMENT:\n{_join_parts(bodies)}"
        user_input += f"\n\nPART TO REWRITE: {title}\nIt must include:{contents}"
        user_input += f"\n\nCHANGES TO MAKE:\n{changes[index]}"
        if instructions:
            user_input += f"\n\nUSER INSTRUCTIONS:\n{instructions}"
        user_input += "\n\nReturn the full part. Keep everything the changes do not affect."
        bodies[index] = _write_part(user_input, srs_ids if covers_all_frs else set())
 
    return _fix_diagrams(f"# System Design and Architecture\n\n{_join_parts(bodies)}")
 