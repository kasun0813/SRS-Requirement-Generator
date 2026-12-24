import json
from llm import ask_text

SYSTEM_PROMPT = """You are a senior Requirements Engineer.
Write a professional Software Requirements Specification in Markdown,
following the IEEE 29148 structure:
1. Introduction (Purpose, Scope, Definitions)
2. Overall Description (Product Perspective, User Roles, Constraints, Assumptions)
3. Functional Requirements: number each as FR-001, FR-002...
   Each has: Description, User Role, Priority (Must/Should/Could),
   Acceptance Criteria (Given/When/Then)
4. Non-Functional Requirements: NFR-001... (performance, security, usability)
5. External Integrations
6. Open Questions
Use only the given requirements. Mark any assumption with [ASSUMPTION].
Rules:
- Always include login/authentication and admin/data setup requirements.
- Each FR must describe exactly ONE capability. Split anything with "and".
- Never use vague words (fast, secure, intuitive) without a number or standard.
- Every integration mentioned anywhere must be listed in External Integrations.
"""

def write_srs(requirements: dict, feedback: list | None = None) -> str:
    user_input = json.dumps(requirements, indent=2)
    if feedback:
        user_input += "\n\nA reviewer found these issues. Fix ALL of them:\n"
        user_input += json.dumps(feedback, indent=2)
    return ask_text(SYSTEM_PROMPT, user_input)