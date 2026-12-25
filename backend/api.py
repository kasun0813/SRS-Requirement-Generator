import time

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from postgrest.exceptions import APIError
from pydantic import BaseModel, Field

import db
from architect_agent import design
from clarifier_agent import clarify
from competitor_agent import analyze
from extractor_agent import extract
from github_agent import (
    GitHubError,
    check_repo,
    create_issue,
    parse_repo,
    plan_issues,
    requirement_ids,
)
from pdf_export import router as pdf_router
from photos import add_photos
from prototype_agent import (
    SCREENS_PER_CALL,
    change_prototype,
    draw_screens,
    missing_screens,
    plan_prototype,
    render_prototype,
)
from reviewer_agent import review
from reviser_agent import revise
from srs_writer_agent import write_srs

app = FastAPI(title="SRS Generator API")

# Small batches keep the AI answers detailed
ISSUES_PER_CALL = 8

# Allow the Next.js frontend to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1):\d+",
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(pdf_router)


class ProjectRequest(BaseModel):
    name: str
    transcript: str
    competitors: str = ""


class Answer(BaseModel):
    question: str
    answer: str


class SrsRequest(BaseModel):
    answers: list[Answer]


class SrsEdit(BaseModel):
    srs: str = Field(min_length=1)


class ReviseRequest(BaseModel):
    instructions: str = Field(min_length=1)


class DesignRequest(BaseModel):
    instructions: str = ""


class PrototypeRequest(BaseModel):
    instructions: str = ""
    start_over: bool = False


class RepoRequest(BaseModel):
    repo: str = Field(min_length=1)


def load_project(project_id: str) -> dict:
    try:
        return db.get_project(project_id)
    except APIError:
        raise HTTPException(status_code=404, detail="Project not found")


def load_editable_project(project_id: str) -> dict:
    """The SRS can only change after it is generated and before it is approved."""
    project = load_project(project_id)
    if project["status"] != "srs_ready":
        raise HTTPException(status_code=409, detail="The SRS cannot be changed now")
    return project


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


@app.put("/projects/{project_id}/srs")
def save_srs(project_id: str, req: SrsEdit):
    load_editable_project(project_id)
    # The old score belongs to the old text, so clear it
    return db.update_project(project_id, {"srs": req.srs, "score": None})


@app.post("/projects/{project_id}/revise")
def revise_srs(project_id: str, req: ReviseRequest):
    project = load_editable_project(project_id)
    srs = revise(project["srs"], req.instructions)
    score = int(review(srs)["score"])
    return db.update_project(project_id, {"srs": srs, "score": score})


@app.post("/projects/{project_id}/approve")
def approve_srs(project_id: str):
    load_editable_project(project_id)
    return db.update_project(project_id, {"status": "approved"})


@app.post("/projects/{project_id}/design")
def generate_design(project_id: str, req: DesignRequest):
    project = load_project(project_id)
    if project["status"] not in ("approved", "design_ready"):
        raise HTTPException(status_code=409, detail="Approve the SRS first")
    document = design(project["srs"], project["design"], req.instructions)
    return db.update_project(project_id, {"design": document, "status": "design_ready"})


@app.post("/projects/{project_id}/prototype")
def generate_prototype(project_id: str, req: PrototypeRequest):
    project = load_project(project_id)
    documents = (project["srs"], project["design"])
    if not project["design"]:
        raise HTTPException(status_code=409, detail="Generate the design first")

    prototype = None if req.start_over else project["prototype"]
    if not prototype:
        prototype = add_photos(plan_prototype(*documents, req.instructions))
        project = db.update_project(project_id, {"prototype": prototype})
    elif req.instructions and not missing_screens(prototype):
        prototype = add_photos(change_prototype(*documents, prototype, req.instructions))
        project = db.update_project(project_id, {"prototype": prototype})

    todo = missing_screens(prototype)
    if not todo and not req.instructions:
        # Every screen is ready, so this call only looks for the missing photos
        return db.update_project(project_id, {"prototype": add_photos(prototype)})

    # Save after every batch, so a second try continues where this one stopped
    for start in range(0, len(todo), SCREENS_PER_CALL):
        batch = todo[start : start + SCREENS_PER_CALL]
        prototype = add_photos(draw_screens(*documents, prototype, batch))
        project = db.update_project(project_id, {"prototype": prototype})
    return project


@app.get("/projects/{project_id}/prototype", response_class=HTMLResponse)
def show_prototype(project_id: str, download: bool = False):
    prototype = load_project(project_id)["prototype"]
    if not prototype:
        raise HTTPException(status_code=404, detail="This project has no prototype yet")
    headers = {"Cache-Control": "no-store"}
    if download:
        headers["Content-Disposition"] = 'attachment; filename="prototype.html"'
    # The downloaded file is for the client, so it opens in Present mode
    return HTMLResponse(render_prototype(prototype, present=download), headers=headers)


@app.put("/projects/{project_id}/repo")
def save_repo(project_id: str, req: RepoRequest):
    project = load_project(project_id)
    if project["issues"]:
        raise HTTPException(status_code=409, detail="This project already has issues in its repo")
    try:
        repo = check_repo(parse_repo(req.repo))
    except GitHubError as error:
        raise HTTPException(status_code=400, detail=str(error))
    return db.update_project(project_id, {"github_repo": repo})


@app.post("/projects/{project_id}/create-issues")
def create_issues(project_id: str):
    project = load_project(project_id)
    if project["status"] == "issues_created":
        raise HTTPException(status_code=409, detail="Issues already created")
    if project["status"] != "design_ready":
        raise HTTPException(status_code=409, detail="Generate the design first")
    if not project["github_repo"]:
        raise HTTPException(status_code=409, detail="Save a GitHub repo for this project first")

    all_ids = requirement_ids(project["srs"])
    if not all_ids:
        raise HTTPException(status_code=409, detail="The SRS has no FR or NFR numbers")

    # Save after every issue, so a second try continues and never creates duplicates
    issues = project["issues"]
    done = {issue["id"] for issue in issues}
    todo = [i for i in all_ids if i not in done]
    for start in range(0, len(todo), ISSUES_PER_CALL):
        batch = todo[start : start + ISSUES_PER_CALL]
        print(f"Writing issues {batch[0]} to {batch[-1]}")
        for plan in plan_issues(project["srs"], project["design"], batch):
            try:
                issues.append(create_issue(project["github_repo"], plan))
            except GitHubError as error:
                raise HTTPException(status_code=502, detail=str(error))
            project = db.update_project(project_id, {"issues": issues})
            time.sleep(1)  # GitHub blocks tokens that create issues too fast

    if len(issues) == len(all_ids):
        project = db.update_project(project_id, {"status": "issues_created"})
    return project
