import json
from llm import ask_json

SYSTEM_PROMPT = """You are a product strategist.
Compare the client's requirements with the competitor details.
Return ONLY JSON:
{"competitor_features": [{"competitor": "...", "feature": "..."}],
 "must_have_gaps": [{"feature": "...", "reason": "...", "seen_in": "..."}],
 "differentiators": ["ideas that would make the client better than competitors"]}
must_have_gaps = features most competitors have that the client is missing.
Only use competitor facts given. Do not invent competitor features."""

def analyze(requirements: dict, competitors: str) -> dict:
    user_input = (f"CLIENT REQUIREMENTS:\n{json.dumps(requirements, indent=2)}"
                  f"\n\nCOMPETITORS:\n{competitors}")
    return ask_json(SYSTEM_PROMPT, user_input)