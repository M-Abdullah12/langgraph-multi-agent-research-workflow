import json
import logging
from collections.abc import AsyncIterator
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.config import Settings
from app.graph import build_workflow, initial_state, summarize_update

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
app = FastAPI(title="LangGraph Multi-Agent Research Workflow")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class WorkflowRequest(BaseModel):
    query: str = Field(min_length=3, max_length=4000)


@app.get("/")
async def home():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
async def health():
    settings = Settings()
    return {
        "status": "ok",
        "configured": bool(settings.openai_api_key),
        "model": settings.openai_model,
    }


@app.post("/api/workflow")
async def run_workflow(request: WorkflowRequest):
    try:
        graph = build_workflow(Settings())
    except ValueError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    async def events() -> AsyncIterator[str]:
        try:
            async for mode, update in graph.astream(
                initial_state(request.query.strip()), stream_mode=["updates", "custom"]
            ):
                if mode == "custom":
                    yield json.dumps(update, ensure_ascii=False) + "\n"
                    continue
                event = summarize_update(update)
                logger.info("Workflow node completed: %s", event["node"])
                yield json.dumps(event, ensure_ascii=False) + "\n"
            yield json.dumps({"node": "complete"}) + "\n"
        except Exception as exc:
            logger.exception("Workflow execution failed")
            yield json.dumps({"node": "error", "message": str(exc)}) + "\n"

    return StreamingResponse(events(), media_type="application/x-ndjson")
