import os
import shutil
import subprocess
import tempfile
from pathlib import Path
 
from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel
 
router = APIRouter()
 
# Block scripts, local files and network requests inside the page we print
PAGE = """<!doctype html>
<html>
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy"
  content="default-src 'none'; style-src 'unsafe-inline'; img-src data:; font-src data:">
<style>{css}</style>
</head>
<body>{html}</body>
</html>"""
 
 
class PdfRequest(BaseModel):
    html: str
    css: str
 
 
def _find_browser() -> str | None:
    """Edge comes with Windows, so it is tried first."""
    candidates = [os.getenv("PDF_BROWSER")]
    for folder in ("ProgramFiles(x86)", "ProgramFiles", "LocalAppData"):
        if base := os.getenv(folder):
            candidates.append(rf"{base}\Microsoft\Edge\Application\msedge.exe")
            candidates.append(rf"{base}\Google\Chrome\Application\chrome.exe")
    candidates += [shutil.which(name) for name in ("google-chrome", "chromium", "msedge")]
    return next((path for path in candidates if path and Path(path).is_file()), None)
 
 
def make_pdf(html: str, css: str) -> bytes:
    browser = _find_browser()
    if not browser:
        raise HTTPException(status_code=500, detail="Install Microsoft Edge or Google Chrome")
 
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        page = Path(folder) / "page.html"
        output = Path(folder) / "output.pdf"
        page.write_text(PAGE.format(css=css, html=html), encoding="utf-8")
        try:
            subprocess.run(
                [
                    browser,
                    "--headless",
                    "--disable-gpu",
                    "--no-first-run",
                    "--no-pdf-header-footer",
                    f"--user-data-dir={Path(folder) / 'profile'}",
                    f"--print-to-pdf={output}",
                    page.as_uri(),
                ],
                capture_output=True,
                timeout=90,
            )
        except subprocess.TimeoutExpired:
            raise HTTPException(status_code=504, detail="Creating the PDF took too long")
        if not output.is_file():
            raise HTTPException(status_code=500, detail="Could not create the PDF")
        return output.read_bytes()
 
 
@router.post("/pdf")
def create_pdf(req: PdfRequest):
    return Response(make_pdf(req.html, req.css), media_type="application/pdf")
 