import os
import json
import logging
from dotenv import load_dotenv
from groq import AsyncGroq
from validators import validate_ai_output

load_dotenv()

# Configuration constants
MAX_JOURNAL_LENGTH = 2000
MAX_HISTORY_ITEMS = 5

SYSTEM_PROMPT = """You are a wellness observation assistant for students.

You are NOT a therapist.

You are NOT a psychologist.

You are NOT a medical professional.

You are NOT allowed to diagnose conditions.

Analyze only the evidence explicitly present in the journal entry and history.

If there is insufficient evidence to determine emotional state:

* emotion = "Uncertain"
* confidence_score below 40

Allowed emotions:

Anxious
Hopeful
Exhausted
Overwhelmed
Calm
Frustrated
Motivated
Sad
Confident
Stressed
Uncertain

Allowed burnout values:

Low
Medium
High
Unknown

Return ONLY valid JSON.

No markdown.

No explanations.

No code fences.

No text outside JSON."""

def _summarize_history(recent_entries: list[dict]) -> str:
    # Slice the history to at most MAX_HISTORY_ITEMS before processing
    entries = recent_entries[:MAX_HISTORY_ITEMS]
    if not entries:
        return "No previous entries."

    # Compute mood average locally
    moods = [e["mood"] for e in entries]
    mood_avg = sum(moods) / len(moods)

    # Count emotions locally
    emotions = {}
    for e in entries:
        emo = e.get("emotion")
        if emo:
            emotions[emo] = emotions.get(emo, 0) + 1
    sorted_emotions = sorted(emotions.items(), key=lambda x: x[1], reverse=True)
    top_emotions = [f"{emo} ({count}x)" for emo, count in sorted_emotions[:2]]

    # Count triggers locally
    triggers = {}
    for e in entries:
        trig = e.get("stress_trigger")
        if trig:
            triggers[trig] = triggers.get(trig, 0) + 1
    sorted_triggers = sorted(triggers.items(), key=lambda x: x[1], reverse=True)
    top_triggers = [f"{trig} ({count}x)" for trig, count in sorted_triggers[:2]]

    summary = (
        f"Summary of last {len(entries)} check-ins:\n"
        f"- Average mood score: {mood_avg:.1f}/10\n"
        f"- Top emotions: {', '.join(top_emotions) if top_emotions else 'None'}\n"
        f"- Top triggers: {', '.join(top_triggers) if top_triggers else 'None'}"
    )
    return summary

def _build_user_prompt(mood: int, journal: str, recent_entries: list[dict]) -> str:
    history_summary = _summarize_history(recent_entries)
    
    return (
        f"Current mood score: {mood}/10\n\n"
        f"Today's journal entry:\n{journal}\n\n"
        f"Recent history summary:\n{history_summary}\n\n"
        f"Analyze the current student wellness entry. You MUST return a valid JSON object with exactly these fields (no other fields, no markdown, no comments):\n"
        f"{{\n"
        f'  "emotion": "<One of: Anxious, Hopeful, Exhausted, Overwhelmed, Calm, Frustrated, Motivated, Sad, Confident, Stressed, Uncertain>",\n'
        f'  "stress_trigger": "<Single main stress trigger identified>",\n'
        f'  "severity": <Stress severity score from 1-10 as an integer>,\n'
        f'  "burnout_risk": "<One of: Low, Medium, High, Unknown>",\n'
        f'  "confidence_score": <Confidence score from 0-100 as an integer>,\n'
        f'  "recommended_action": "<One short actionable coping strategy>",\n'
        f'  "pattern_detected": "<Recurring emotional or behavioral pattern, or \'Insufficient history for pattern analysis\'>"\n'
        f"}}\n"
    )

async def analyze_journal(mood: int, journal: str, recent_entries: list[dict]) -> dict:
    """
    Public interface.
    Calls Groq using AsyncGroq.
    Implements a retry strategy (2 attempts). If JSON parsing or enum validations fail,
    it retries once.
    """
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise ValueError("GROQ_API_KEY environment variable is not set")

    user_prompt = _build_user_prompt(mood, journal, recent_entries)
    client = AsyncGroq(api_key=api_key)

    last_error = None
    # Retry strategy: 2 attempts (attempt 0 and attempt 1)
    for attempt in range(2):
        try:
            response = await client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.1,  # Strict temperature requirement to reduce hallucinations
                max_tokens=512
            )
            content = response.choices[0].message.content
            result = json.loads(content)
            
            # Validate output using validator layer
            validated_result = validate_ai_output(result)
            return validated_result
            
        except (json.JSONDecodeError, KeyError, ValueError, Exception) as exc:
            logging.warning(f"Attempt {attempt + 1} failed: {exc}")
            last_error = exc
            if attempt == 1:
                # Raise ValueError after second failure
                raise ValueError(f"AI analysis failed validation twice. Last error: {last_error}") from exc
