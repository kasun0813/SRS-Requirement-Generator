import json
from llm import ask_json

SYSTEM_PROMPT = """You are a senior Business Analyst.
Read the client meeting transcript and extract requirements.
Return ONLY JSON with these keys:
- product_goals: list of strings
- user_roles: list of {name, description}
- features: list of {name, description, user_role}
- integrations: list of strings
- constraints: list of strings
Do not invent facts that are not in the transcript."""

def extract(transcript: str) -> dict:
    return ask_json(SYSTEM_PROMPT, transcript)

if __name__ == "__main__":
    with open("sample_transcript.txt", encoding="utf-8") as f:
        print(json.dumps(extract(f.read()), indent=2))