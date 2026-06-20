from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
import os
import logging

from models import AnalyzeRequest, AnalysisResult, HistoryEntry
from database import init_db, save_entry, get_recent_entries, get_history
from ai_client import analyze_journal

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize the secure database on startup
    await init_db()
    yield

app = FastAPI(title="MindLens AI Secure", lifespan=lifespan)

@app.post("/analyze", response_model=AnalysisResult)
async def analyze_entry(request: AnalyzeRequest):
    # 1. Quality Check: Check if journal entry is at least 5 words long
    if len(request.journal.split()) < 5:
        raise HTTPException(status_code=400, detail="Please provide a more detailed journal entry.")
        
    try:
        # 2. Fetch last 5 entries to compute summary statistics
        recent_entries = await get_recent_entries(5)
        
        # 3. Call AI client which handles local summarization and validation with 2 retries
        ai_res = await analyze_journal(request.mood, request.journal, recent_entries)
        
        # 4. Save results to the database
        entry_id = await save_entry(
            mood=request.mood,
            journal=request.journal,
            emotion=ai_res["emotion"],
            stress_trigger=ai_res["stress_trigger"],
            severity=ai_res["severity"],
            burnout_risk=ai_res["burnout_risk"],
            confidence_score=ai_res["confidence_score"],
            recommendation=ai_res["recommended_action"],
            pattern_detected=ai_res["pattern_detected"]
        )
        
        # 5. Return JSON payload
        return AnalysisResult(
            id=entry_id,
            emotion=ai_res["emotion"],
            stress_trigger=ai_res["stress_trigger"],
            severity=ai_res["severity"],
            burnout_risk=ai_res["burnout_risk"],
            confidence_score=ai_res["confidence_score"],
            recommended_action=ai_res["recommended_action"],
            pattern_detected=ai_res["pattern_detected"]
        )
    except ValueError as exc:
        # Validate/retry errors propagated as a Bad Gateway (502) error
        logging.error(f"Validation error: {exc}")
        raise HTTPException(status_code=502, detail="AI analysis failed. Please try again.") from exc
    except Exception as exc:
        # Unexpected errors return HTTP 500 "Internal server error" without stack trace
        logging.exception("Unexpected backend failure:")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/history", response_model=list[HistoryEntry])
async def fetch_history(limit: int = Query(10, ge=1, le=50)):
    try:
        entries = await get_history(limit)
        return [
            HistoryEntry(
                id=entry["id"],
                mood=entry["mood"],
                emotion=entry.get("emotion"),
                burnout_risk=entry.get("burnout_risk"),
                confidence_score=entry.get("confidence_score"),
                created_at=entry["created_at"]
            )
            for entry in entries
        ]
    except Exception as exc:
        logging.exception("Could not fetch history:")
        raise HTTPException(status_code=500, detail="Internal server error")

# Mount static frontend assets last
frontend_dir = os.path.join(os.path.dirname(__file__), "frontend")
if not os.path.exists(frontend_dir):
    os.makedirs(frontend_dir, exist_ok=True)

app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")
