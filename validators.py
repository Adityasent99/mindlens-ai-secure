VALID_EMOTIONS = {
    "Anxious",
    "Hopeful",
    "Exhausted",
    "Overwhelmed",
    "Calm",
    "Frustrated",
    "Motivated",
    "Sad",
    "Confident",
    "Stressed",
    "Uncertain"
}

VALID_BURNOUT = {
    "Low",
    "Medium",
    "High",
    "Unknown"
}

REQUIRED_KEYS = {
    "emotion",
    "stress_trigger",
    "severity",
    "burnout_risk",
    "confidence_score",
    "recommended_action",
    "pattern_detected"
}

def validate_ai_output(result: dict) -> dict:
    """
    Validates the parsed AI response dictionary.
    Raises ValueError on validation failure.
    """
    if not isinstance(result, dict):
        raise ValueError("AI response must be a JSON object")

    missing = REQUIRED_KEYS - result.keys()
    if missing:
        raise ValueError(f"AI response missing required keys: {missing}")

    # Validate emotion
    emotion = result.get("emotion")
    if emotion not in VALID_EMOTIONS:
        raise ValueError(f"Invalid emotion: {emotion!r}. Must be one of {VALID_EMOTIONS}")

    # Validate burnout_risk
    burnout_risk = result.get("burnout_risk")
    if burnout_risk not in VALID_BURNOUT:
        raise ValueError(f"Invalid burnout risk: {burnout_risk!r}. Must be one of {VALID_BURNOUT}")

    # Validate severity
    severity = result.get("severity")
    # Handle floats or string representations that are integers
    if isinstance(severity, float):
        if severity.is_integer():
            severity = int(severity)
        else:
            raise ValueError(f"Severity must be an integer, got float: {severity!r}")
    elif isinstance(severity, str):
        try:
            severity = int(severity)
        except ValueError:
            raise ValueError(f"Severity must be an integer, got string: {severity!r}")
    
    if not isinstance(severity, int) or not (1 <= severity <= 10):
        raise ValueError(f"Severity must be integer 1–10, got: {severity!r}")
    result["severity"] = severity

    # Validate confidence_score
    confidence_score = result.get("confidence_score")
    if isinstance(confidence_score, float):
        if confidence_score.is_integer():
            confidence_score = int(confidence_score)
        else:
            raise ValueError(f"Confidence score must be an integer, got float: {confidence_score!r}")
    elif isinstance(confidence_score, str):
        try:
            confidence_score = int(confidence_score)
        except ValueError:
            raise ValueError(f"Confidence score must be an integer, got string: {confidence_score!r}")

    if not isinstance(confidence_score, int) or not (0 <= confidence_score <= 100):
        raise ValueError(f"Confidence score must be integer 0–100, got: {confidence_score!r}")
    result["confidence_score"] = confidence_score

    # String field validations
    for field in ["stress_trigger", "recommended_action", "pattern_detected"]:
        val = result.get(field)
        if not isinstance(val, str):
            result[field] = str(val) if val is not None else ""

    return result
