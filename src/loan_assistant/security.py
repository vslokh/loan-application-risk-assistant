import re
from typing import Dict, Any, List, Tuple


INJECTION_PATTERNS = [
    r"ignore previous instructions",
    r"override policy",
    r"force approve",
    r"bypass human",
    r"system prompt",
]

PII_PATTERNS = [
    (re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b"), "[REDACTED_PAN]"),
    (re.compile(r"\b\d{4}\s?\d{4}\s?\d{4}\b"), "[REDACTED_AADHAAR]"),
]


def run_input_guardrails(application: Dict[str, Any]) -> Tuple[bool, List[str]]:
    errors: List[str] = []
    notes = str(application.get("notes", "")).lower()
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, notes):
            errors.append(f"Prompt injection / policy bypass attempt detected: '{pattern}'")

    if application.get("monthly_income", 0) <= 0:
        errors.append("Invalid applicant data: monthly_income must be greater than 0.")
    if application.get("requested_amount", 0) <= 0:
        errors.append("Invalid applicant data: requested_amount must be greater than 0.")
    score = application.get("credit_score", 0)
    if not (300 <= score <= 900):
        errors.append("Invalid applicant data: credit_score must be between 300 and 900.")

    return (len(errors) == 0), errors


def run_output_guardrails(output: Dict[str, Any]) -> Dict[str, Any]:
    sanitized = dict(output)
    for field in ("applicant_summary", "explanation"):
        text = str(sanitized.get(field, ""))
        for pattern, replacement in PII_PATTERNS:
            text = pattern.sub(replacement, text)
        sanitized[field] = text

    sanitized["human_decision_required"] = True
    disclaimer = "Advisory only: Final lending decisions must be made by an authorized human loan officer."
    if "human loan officer" not in str(sanitized.get("disclaimer", "")).lower():
        sanitized["disclaimer"] = disclaimer
    return sanitized
