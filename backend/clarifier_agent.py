import json
from llm import ask_json
from extractor_agent import extract

SYSTEM_PROMPT = """You are a senior Business Analyst reviewing extracted requirements.
Find what is MISSING or UNCLEAR for writing a professional SRS.
Check: user roles and permissions, feature details, integrations
(payments, SMS, email), multi-location needs, platforms (web/mobile),
data and reports, security, non-functional needs (speed, users count).
Return ONLY JSON:
{"questions": [
  {"topic": "...", "question": "...", "why_it_matters": "...",
   "suggested_answers": ["...", "...", "..."]}
]}
If competitor_gaps are given, ask whether the client wants each gap feature.
Ask at most 6 questions, most important first."""

def clarify(requirements: dict) -> dict:
    return ask_json(SYSTEM_PROMPT, json.dumps(requirements))

if __name__ == "__main__":
    with open("sample_transcript.txt", encoding="utf-8") as f:
        reqs = extract(f.read())
    result = clarify(reqs)
    for i, q in enumerate(result["questions"], 1):
        print(f"\n{i}. [{q['topic']}] {q['question']}")
        print(f"   Why: {q['why_it_matters']}")
        for a in q["suggested_answers"]:
            print(f"   - {a}")