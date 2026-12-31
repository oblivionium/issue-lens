from pathlib import Path

from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles

from triage_agent.schemas import IssueInput, TriageResult
from triage_agent.settings import get_settings
from triage_agent.workflow import analyze_issue


app = FastAPI(
    title="IssueLens",
    description="Evidence-led, read-only review for public issue reports.",
    version="0.2.0",
)
FRONTEND_DIR = Path(__file__).resolve().parents[1] / "frontend" / "dist"
FRONTEND_INDEX = FRONTEND_DIR / "index.html"


@app.get("/api/health")
def health() -> dict[str, object]:
    settings = get_settings()
    if settings.nebius_api_key and settings.nebius_model:
        inference = "nebius"
    elif settings.model_provider.casefold() in {"openrouter", "cloud"}:
        inference = "cloud" if settings.cloud_api_key else "cloud (key missing)"
    elif settings.model_provider.casefold() in {"ollama", "local"}:
        inference = "ollama"
    else:
        inference = "rules / mock"
    return {
        "status": "ok",
        "integrations": {
            "inference": inference,
            "tavily": "configured" if settings.tavily_api_key else "not configured",
            "github": "authenticated" if settings.github_token else "public read-only",
        },
    }


@app.post("/api/triage", response_model=TriageResult)
def triage(report: IssueInput) -> TriageResult:
    try:
        result = analyze_issue(report.model_dump(mode="json"))
        if result.get("error"):
            raise HTTPException(status_code=422, detail=result["error"])
        return TriageResult.model_validate(result)
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(
            status_code=502,
            detail=f"The review could not be completed ({type(error).__name__}). Check server configuration and logs.",
        ) from error


if FRONTEND_DIR.is_dir():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIR / "assets"), name="assets")


@app.get("/", include_in_schema=False)
def index() -> Response:
    if FRONTEND_INDEX.is_file():
        return FileResponse(FRONTEND_INDEX)
    return PlainTextResponse(
        "Frontend is not built yet. From frontend/ run npm install and npm run build.",
        status_code=503,
    )


@app.get("/{path:path}", include_in_schema=False)
def frontend_route(path: str) -> Response:
    if path.startswith("api/"):
        raise HTTPException(status_code=404, detail="Not found")
    if FRONTEND_INDEX.is_file():
        requested = (FRONTEND_DIR / path).resolve()
        if requested.is_relative_to(FRONTEND_DIR.resolve()) and requested.is_file():
            return FileResponse(requested)
        return FileResponse(FRONTEND_INDEX)
    return PlainTextResponse("Frontend is not built yet.", status_code=404)
