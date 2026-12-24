from fastapi import FastAPI
from pydantic import BaseModel
from extractor_agent import extract
from competitor_agent import analyze
from clarifier_agent import clarify
from srs_writer_agent import write_srs
from reviewer_agent import review
from github_agent import plan_issues, create_issue
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="SRS Generator API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class AnalyzeRequest(BaseModel):
    transcript: str
    competitors: str = ""

class Answer(BaseModel):
    question: str
    answer: str

class SrsRequest(BaseModel):
    transcript: str
    answers: list[Answer]

class IssuesRequest(BaseModel):
    srs: str

@app.get("/")
def health():
    return {"status": "ok"}

@app.post("/analyze")
def analyze_endpoint(req: AnalyzeRequest):
    reqs = extract(req.transcript)
    gaps = analyze(reqs, req.competitors)["must_have_gaps"] if req.competitors else []
    questions = clarify({"transcript": req.transcript, "requirements": reqs,
                         "competitor_gaps": gaps})["questions"]
    return {"requirements": reqs, "competitor_gaps": gaps, "questions": questions}

@app.post("/generate-srs")
def generate_srs_endpoint(req: SrsRequest):
    qa = "\n\n".join(f"Q: {a.question}\nA: {a.answer}" for a in req.answers)
    final_reqs = extract(req.transcript + "\n\nClarifications:\n" + qa)
    srs = write_srs(final_reqs)
    for round_no in range(3):
        result = review(srs)
        if result["score"] >= 8 or round_no == 2:
            break
        srs = write_srs(final_reqs, result["issues"])
    return {"requirements": final_reqs, "srs": srs, "score": result["score"]}

@app.post("/create-issues")
def create_issues_endpoint(req: IssuesRequest):
    urls = [create_issue(i) for i in plan_issues(req.srs)]
    return {"created": len(urls), "urls": urls}