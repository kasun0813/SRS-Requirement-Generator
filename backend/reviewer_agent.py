from llm import ask_json

SYSTEM_PROMPT = """You are a strict QA lead reviewing an SRS document.
Check for:
- Missing core features (login/auth, admin management, data setup)
- Contradictions (a feature mentioned but never defined)
- Requirements that combine multiple things (must be split)
- Vague words without numbers ("fast", "easy", "secure")
- Integrations mentioned but not listed
- For every item a user views, check that another requirement creates and updates it.
- For every user role, check that a requirement covers how accounts for that role are created.
- For every payment or external integration, check that failure cases are covered.
- Report each missing requirement as an issue and lower the score for it.
Return ONLY JSON:
{"score": 1-10, "issues": [{"section": "...", "problem": "...", "fix": "..."}]}
Score 8+ only if the SRS is ready for developers."""

def review(srs: str) -> dict:
    return ask_json(SYSTEM_PROMPT, srs)