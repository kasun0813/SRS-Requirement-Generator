import os
import re
 
import requests
from dotenv import load_dotenv
 
from llm import ask_json
 
load_dotenv()
 
API_URL = "https://api.github.com"
 
SYSTEM_PROMPT = """You are a tech lead turning an approved SRS and its design document into GitHub issues.
Write exactly one issue for each requirement ID you are asked for. A developer must be able to
start from the issue alone, so copy the exact table, field, endpoint and screen names from the design.
Rules:
- Use only tables, endpoints, screens and edge cases that the design contains. Never invent one.
- List only what this requirement needs. Return an empty list when nothing in the design applies.
- Write each list item as one plain string without a bullet or a checkbox.
- Write 2 to 5 acceptance criteria: the normal case, and what the user sees when the input is wrong or not allowed.
- Write every edge case as "situation: expected result". Take the result from the design. If the design does not say it, write "situation: result not decided, ask the client".
- For each table, list only the fields this requirement reads or writes.
Return ONLY JSON:
{"issues": [{
  "id": "FR-001",
  "title": "short title without the ID",
  "description": "what to build and why, in 2 to 4 sentences",
  "user_role": "...",
  "priority": "must, should or could",
  "acceptance_criteria": ["Given ..., when ..., then ..."],
  "tables": ["Orders: status, total_amount, customer_id"],
  "endpoints": ["POST /api/orders - create an order (Customer)"],
  "screens": ["Checkout"],
  "edge_cases": ["Double click on Pay: only one order is created"]
}]}"""
 
# (heading in the issue, key in the AI answer, start of each line)
SECTIONS = [
    ("Acceptance criteria", "acceptance_criteria", "- [ ] "),
    ("Database tables", "tables", "- "),
    ("API endpoints", "endpoints", "- "),
    ("Screens", "screens", "- "),
    ("Edge cases", "edge_cases", "- [ ] "),
]
 
 
class GitHubError(Exception):
    """A GitHub problem with a message the user can act on."""
 
 
def requirement_ids(srs: str) -> list[str]:
    """Return every FR and NFR number in the SRS, FRs first."""
    ids = set(re.findall(r"\bN?FR-\d+\b", srs))
    return sorted(ids, key=lambda i: (i.startswith("NFR"), int(i.split("-")[1])))
 
 
def plan_issues(srs: str, design: str, ids: list[str]) -> list[dict]:
    """Ask the AI for one issue per ID. IDs the AI skips are missing from the result."""
    # The tables in the design repeat what the diagrams show, so leave the diagrams out
    design = re.sub(r"```mermaid\n.*?```", "", design, flags=re.DOTALL)
    user_input = f"APPROVED SRS:\n{srs}\n\nDESIGN DOCUMENT:\n{design}"
    user_input += f"\n\nWRITE ISSUES FOR: {', '.join(ids)}"
    planned = {issue.get("id"): issue for issue in ask_json(SYSTEM_PROMPT, user_input)["issues"]}
    return [_format_issue(planned[i]) for i in ids if i in planned]
 
 
def _format_issue(plan: dict) -> dict:
    body = f"{plan.get('description', '')}\n\n**User role:** {plan.get('user_role') or 'All'}"
    for heading, key, prefix in SECTIONS:
        items = plan.get(key) or []
        if isinstance(items, str):
            items = [items]
        if items:
            body += f"\n\n### {heading}\n" + "\n".join(f"{prefix}{item}" for item in items)
 
    priority = str(plan.get("priority", "")).lower()
    if priority not in ("must", "should", "could"):
        priority = "should"
    kind = "non-functional" if plan["id"].startswith("NFR") else "feature"
    return {
        "id": plan["id"],
        "title": f"{plan['id']}: {plan.get('title') or 'Untitled'}",
        "body": body,
        "labels": [kind, f"priority: {priority}"],
    }
 
 
def parse_repo(text: str) -> str:
    """Accept owner/name or a GitHub link, and return owner/name."""
    match = re.fullmatch(
        r"(?:https?://)?(?:www\.)?(?:github\.com/)?([\w-]+/[\w.-]+?)(?:\.git)?/?", text.strip()
    )
    if not match:
        raise GitHubError("Write the repo as owner/name, or paste its GitHub link")
    return match.group(1)
 
 
def _request(method: str, path: str, **kwargs) -> dict:
    try:
        response = requests.request(
            method,
            f"{API_URL}{path}",
            headers={
                "Authorization": f"Bearer {os.getenv('GITHUB_TOKEN')}",
                "Accept": "application/vnd.github+json",
            },
            timeout=30,
            **kwargs,
        )
    except requests.RequestException as error:
        raise GitHubError("Could not reach GitHub. Check your internet connection") from error
 
    if response.ok:
        return response.json()
    print(f"GitHub error {response.status_code}: {response.text}")
    if response.status_code == 401:
        raise GitHubError("GitHub did not accept GITHUB_TOKEN. It may be wrong or expired")
    if response.status_code == 404:
        raise GitHubError("Repo not found, or GITHUB_TOKEN has no access to it")
    if response.status_code in (403, 429):
        raise GitHubError(
            "GitHub refused. Give GITHUB_TOKEN the Issues: Read and write permission for this repo. "
            "If it already has it, wait a few minutes and try again"
        )
    raise GitHubError(f"GitHub returned error {response.status_code}. See the backend terminal")
 
 
def check_repo(repo: str) -> str:
    """Make sure the repo can take issues, and return its real name."""
    data = _request("GET", f"/repos/{repo}")
    if data["archived"] or not data["has_issues"]:
        raise GitHubError("This repo is archived or its Issues tab is turned off")
    return data["full_name"]
 
 
def create_issue(repo: str, issue: dict) -> dict:
    """Create one issue on GitHub and return what we store about it."""
    payload = {key: issue[key] for key in ("title", "body", "labels")}
    data = _request("POST", f"/repos/{repo}/issues", json=payload)
    return {"id": issue["id"], "title": issue["title"], "url": data["html_url"]}
 