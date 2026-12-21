import os, json, requests
from dotenv import load_dotenv
from llm import ask_json

load_dotenv()
TOKEN = os.getenv("GITHUB_TOKEN")
REPO = os.getenv("GITHUB_REPO")

SYSTEM_PROMPT = """You are a Scrum Master. Convert this SRS into GitHub issues.
Create one issue per functional requirement (FR) and one per NFR.
Return ONLY JSON:
{"issues": [{"title": "FR-001: ...", "body": "markdown with Description,
User Role and Acceptance Criteria as a checklist (- [ ] ...)",
"labels": ["feature" or "non-functional", "priority: must/should/could"]}]}"""

def plan_issues(srs: str) -> list:
    return ask_json(SYSTEM_PROMPT, srs)["issues"]

def create_issue(issue: dict) -> str:
    r = requests.post(
        f"https://api.github.com/repos/{REPO}/issues",
        headers={"Authorization": f"Bearer {TOKEN}",
                 "Accept": "application/vnd.github+json"},
        json=issue,
    )
    r.raise_for_status()
    return r.json()["html_url"]

if __name__ == "__main__":
    with open("SRS.md", encoding="utf-8") as f:
        issues = plan_issues(f.read())

    for i in issues:
        print(f"- {i['title']}  {i['labels']}")
    if input(f"\nCreate {len(issues)} issues in {REPO}? (y/n): ") != "y":
        exit()

    for i in issues:
        print("✅", create_issue(i))