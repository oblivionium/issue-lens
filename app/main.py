from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

from app.config import get_settings
from app.schemas import IssueReport, TriageResult
from app.services.triage import TriageServiceError, triage_report


app = FastAPI(
    title="IssueLens",
    description="Evidence-led first-pass triage for open-source bug reports.",
    version="0.1.0",
)
INDEX_FILE = Path(__file__).parent / "static" / "index.html"


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(INDEX_FILE)


@app.get("/api/health")
def health() -> dict[str, object]:
    settings = get_settings()
    nebius_ready = bool(settings.nebius_api_key and settings.nebius_model)
    cloud_ready = bool(settings.cloud_api_key and settings.cloud_model)
    return {
        "status": "ok",
        "integrations": {
            "nebius": nebius_ready,
            "cloud": cloud_ready,
            "cloud_provider": settings.cloud_provider if cloud_ready else None,
            "tavily": "keyed" if settings.tavily_api_key else "keyless",
            "inference": "nebius" if nebius_ready else settings.cloud_provider if cloud_ready else "local-or-rules",
        },
    }


@app.post("/api/triage", response_model=TriageResult)
def triage(report: IssueReport) -> TriageResult:
    try:
        return triage_report(report, get_settings())
    except TriageServiceError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error
    except Exception as error:
        raise HTTPException(
            status_code=502,
            detail="Triage service request failed. Check the server log and API configuration.",
        ) from error
