from pydantic import BaseModel, Field, field_validator
from typing import Optional

class AnalyzeRequest(BaseModel):
    mood: int = Field(..., ge=1, le=10, description="Mood score 1–10")
    journal: str = Field(..., min_length=1, max_length=2000)

    @field_validator("mood")
    @classmethod
    def mood_must_be_valid(cls, v):
        if not (1 <= v <= 10):
            raise ValueError("Mood must be between 1 and 10")
        return v

class AnalysisResult(BaseModel):
    id: int
    emotion: Optional[str]
    stress_trigger: Optional[str]
    severity: int
    burnout_risk: Optional[str]
    confidence_score: int
    recommended_action: Optional[str]
    pattern_detected: Optional[str]

class HistoryEntry(BaseModel):
    id: int
    mood: int
    emotion: Optional[str]
    burnout_risk: Optional[str]
    confidence_score: Optional[int]
    created_at: str
