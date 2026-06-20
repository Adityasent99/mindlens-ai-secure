import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from unittest.mock import patch, AsyncMock

# Override env vars before imports
import os
os.environ["DB_PATH"] = ":memory:"
os.environ["GROQ_API_KEY"] = "test-key"

from main import app

@pytest.fixture(scope="session")
def event_loop_policy():
    import asyncio
    return asyncio.DefaultEventLoopPolicy()

@pytest.mark.asyncio
async def test_analyze_success():
    """Test 1: Valid analysis returns HTTP 200 with correct fields."""
    mock_result = {
        "emotion": "Anxious",
        "stress_trigger": "exam pressure",
        "severity": 7,
        "burnout_risk": "Medium",
        "confidence_score": 85,
        "recommended_action": "Take a 10-minute walk before studying.",
        "pattern_detected": "Insufficient history for pattern analysis"
    }
    with patch("main.analyze_journal", new_callable=AsyncMock, return_value=mock_result), \
         patch("main.get_recent_entries", new_callable=AsyncMock, return_value=[]), \
         patch("main.save_entry", new_callable=AsyncMock, return_value=1):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post("/analyze", json={
                "mood": 6, 
                "journal": "Feeling nervous about mocks and exams coming up." # >= 5 words
            })
            
    assert response.status_code == 200
    data = response.json()
    assert data["emotion"] == "Anxious"
    assert data["severity"] == 7
    assert data["confidence_score"] == 85
    assert "id" in data

@pytest.mark.asyncio
async def test_analyze_invalid_mood():
    """Test 2: Mood > 10 must return HTTP 422 Unprocessable Entity."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/analyze", json={
            "mood": 15, 
            "journal": "Feeling nervous about mocks and exams coming up."
        })
    assert response.status_code == 422

@pytest.mark.asyncio
async def test_analyze_low_confidence():
    """Test 3: Confidence score below 40 returns valid response payload for UI banner rendering."""
    mock_result = {
        "emotion": "Uncertain",
        "stress_trigger": "unknown",
        "severity": 5,
        "burnout_risk": "Unknown",
        "confidence_score": 35, # Below 40
        "recommended_action": "Please provide more details.",
        "pattern_detected": "Insufficient history for pattern analysis"
    }
    with patch("main.analyze_journal", new_callable=AsyncMock, return_value=mock_result), \
         patch("main.get_recent_entries", new_callable=AsyncMock, return_value=[]), \
         patch("main.save_entry", new_callable=AsyncMock, return_value=1):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post("/analyze", json={
                "mood": 5, 
                "journal": "Feeling a bit strange today."
            })
            
    assert response.status_code == 200
    data = response.json()
    assert data["confidence_score"] < 40 or data["emotion"] == "Uncertain"
    assert data["confidence_score"] == 35
