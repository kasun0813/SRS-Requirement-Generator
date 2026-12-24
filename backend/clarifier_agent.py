import json
from llm import ask_json
from extractor_agent import extract

SYSTEM_PROMPT = """You are a senior Business Analyst reviewing extracted requirements.
Find what is MISSING or UNCLEAR for writing a professional SRS.
Check: user roles and permissions, feature details, integrations
(payments, SMS, email), multi-location needs, platforms (web/mobile),
data and reports, security, non-functional needs (speed, users count).
- First decide the project type: public website, e-commerce, booking, internal system, SaaS, mobile app, AI app, or a mix.
- For every project, check: goal and success measure, users and roles, number of users, version 1 scope, platform, data and privacy, existing data to move, integrations, speed, security, downtime, languages, budget, deadline, team skills, hosting, and who maintains it.
- Then check what that type needs. Public website: SEO, content editing, analytics. E-commerce: stock, delivery, refunds, tax. Booking: double booking, cancellation, time zones. Internal system: permissions, reports, audit log. SaaS: tenant separation, subscriptions. Mobile app: offline use, push notifications, store rules. AI app: running cost, wrong answers, data privacy. For any other type, work out its usual needs yourself.
- Also check: branding and design examples, who provides the text and photos and by when, accessibility needs, who owns the domain, hosting and code, and how changes after launch are handled.
- Do not ask about all of them. Skip what the input already answers. Ask first the questions whose answers would change the tech stack, the cost or the deadline the most.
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