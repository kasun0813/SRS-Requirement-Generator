from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from postgrest.exceptions import APIError
from pydantic import BaseModel

import db
from clarifier_agent import clarify
from competitor_agent import analyze
from extractor_agent import extract
from github_agent import create_issue, plan_issues
from reviewer_agent import review
from srs_writer_agent import write_srs

app = FastAPI(title="SRS Generator API")

# Allow the Next.js frontend to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3001"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ProjectRequest(BaseModel):
    name: str
    transcript: str
    competitors: str = ""


class Answer(BaseModel):
    question: str
    answer: str


class SrsRequest(BaseModel):
    answers: list[Answer]


def load_project(project_id: str) -> dict:
    try:
        return db.get_project(project_id)
    except APIError:
        raise HTTPException(status_code=404, detail="Project not found")


@app.get("/")
def health():
    return {"status": "ok"}


@app.post("/projects")
def create_project(req: ProjectRequest):
    return db.create_project(req.model_dump())


@app.get("/projects")
def list_projects():
    return db.list_projects()


@app.get("/projects/{project_id}")
def get_project(project_id: str):
    return load_project(project_id)


@app.post("/projects/{project_id}/analyze")
def analyze_project(project_id: str):
    project = load_project(project_id)
    reqs = extract(project["transcript"])
    gaps = []
    if project["competitors"]:
        gaps = analyze(reqs, project["competitors"])["must_have_gaps"]
    questions = clarify({
        "transcript": project["transcript"],
        "requirements": reqs,
        "competitor_gaps": gaps,
    })["questions"]
    return db.update_project(project_id, {
        "requirements": reqs,
        "questions": questions,
        "status": "questions",
    })


@app.post("/projects/{project_id}/generate-srs")
def generate_srs(project_id: str, req: SrsRequest):
    project = load_project(project_id)
    qa = "\n\n".join(f"Q: {a.question}\nA: {a.answer}" for a in req.answers)
    final_reqs = extract(project["transcript"] + "\n\nClarifications:\n" + qa)
    srs = write_srs(final_reqs)

    # Review up to 3 times and rewrite while the score is below 8
    for round_no in range(3):
        result = review(srs)
        if result["score"] >= 8 or round_no == 2:
            break
        srs = write_srs(final_reqs, result["issues"])

    return db.update_project(project_id, {
        "requirements": final_reqs,
        "answers": [a.model_dump() for a in req.answers],
        "srs": srs,
        "score": int(result["score"]),
        "status": "srs_ready",
    })


@app.post("/projects/{project_id}/create-issues")
def create_issues(project_id: str):
    project = load_project(project_id)
    if not project["srs"]:
        raise HTTPException(status_code=400, detail="Generate the SRS first")
    if project["status"] == "issues_created":
        raise HTTPException(status_code=409, detail="Issues already created")
    urls = [create_issue(issue) for issue in plan_issues(project["srs"])]
    db.update_project(project_id, {"status": "issues_created"})
    return {"created": len(urls), "urls": urls}