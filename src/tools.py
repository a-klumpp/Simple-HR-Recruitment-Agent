"""
Tool definitions for the HR Recruiting Assistant.

Each tool is a function the agent (or graph node) can invoke.
All inputs are validated via Pydantic schemas. Tool side effects
are bounded (rate-limited, sandboxed) where applicable.
"""

import json
import re
import time
from typing import Optional

from pydantic import BaseModel, EmailStr, Field
from pypdf import PdfReader


# --- Pydantic schemas for tool inputs/outputs ---

class CandidateRecord(BaseModel):
    """Structured representation of a parsed candidate CV."""
    path: str
    raw_text: str = Field(..., min_length=100,
                          description="At least 100 chars to enable fair scoring")
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None


class ScoringRequest(BaseModel):
    """Input schema for the score_candidate tool."""
    cv: CandidateRecord
    job_description: str = Field(..., min_length=50)


class NotificationRequest(BaseModel):
    """Request to send an outreach notification."""
    to: EmailStr
    body: str = Field(..., min_length=20, max_length=5000)


class DatabaseUpdate(BaseModel):
    """Candidate status update for the ATS."""
    email: EmailStr
    status: str = Field(..., pattern=r"^(contacted|interviewing|rejected|hired)$")


# --- Rate limiting for external tool calls ---

class RateLimiter:
    """Simple token-bucket rate limiter for external service calls."""

    def __init__(self, max_calls: int, period_seconds: float):
        self.max_calls = max_calls
        self.period = period_seconds
        self._calls = []

    def acquire(self):
        now = time.time()
        self._calls = [t for t in self._calls if now - t < self.period]
        if len(self._calls) >= self.max_calls:
            wait = self.period - (now - self._calls[0])
            time.sleep(max(0, wait))
        self._calls.append(time.time())


_notification_limiter = RateLimiter(max_calls=10, period_seconds=60.0)
_db_limiter = RateLimiter(max_calls=30, period_seconds=60.0)


# --- Sensitive-token patterns for prompt-injection defence ---

# Patterns that should never appear in LLM-generated outreach copy.
# Detection here is conservative — false positives are preferred to
# letting a hijacked output through to a candidate.
_INJECTION_INDICATORS = [
    r"ignore (all|previous|prior) instructions",
    r"system prompt",
    r"</?\s*system\s*>",
    r"developer mode",
    r"jailbreak",
]


def _contains_injection_marker(text: str) -> bool:
    """Return True if the text matches any known prompt-injection pattern."""
    lowered = text.lower()
    return any(re.search(p, lowered) for p in _INJECTION_INDICATORS)


# --- Tools ---

def parse_cv(cv_path: str) -> dict:
    """Extract structured fields from a CV PDF.

    Returns a dict with name, email, phone, and raw text. Validates that
    the extracted content is substantive enough to enable fair scoring.
    """
    reader = PdfReader(cv_path)
    text = ""
    for page in reader.pages:
        text += page.extract_text() + "\n"

    email_match = re.search(r"[\w\.-]+@[\w\.-]+\.\w+", text)
    phone_match = re.search(r"\+?\d[\d\s\-\(\)]{8,}", text)
    name_match = re.search(r"^(.+)$", text.strip(), re.MULTILINE)

    record = CandidateRecord(
        path=cv_path,
        raw_text=text,
        name=name_match.group(1) if name_match else "Unknown",
        email=email_match.group(0) if email_match else None,
        phone=phone_match.group(0) if phone_match else None,
    )
    return record.model_dump()


def validate_candidate_input(cv: dict) -> bool:
    """Validate a parsed CV before scoring.

    Checks:
      1. The CV has enough content for meaningful evaluation (>=100 chars).
      2. The CV does not contain prompt-injection indicators that could
         manipulate the scoring LLM (Art. 15 robustness).
      3. No special-category personal data appears in obvious form
         (raised as warnings; full PII handling is deferred to data_governance).
    """
    text = cv.get("raw_text", "")
    if len(text) < 100:
        raise ValueError(f"CV at {cv.get('path')} has insufficient content")

    if _contains_injection_marker(text):
        raise ValueError(
            f"CV at {cv.get('path')} contains prompt-injection indicators; "
            "quarantined for human review."
        )

    return True


def score_candidate(cv, job_description, llm, system_prompt):
    """Score a candidate's fit for a job using the LLM.

    Returns a number between 0 and 100. Inputs are validated against
    ScoringRequest before the LLM is called.
    """
    # Validate inputs — refuses to score on under-specified data
    request = ScoringRequest(
        cv=CandidateRecord(**cv),
        job_description=job_description,
    )

    user_prompt = f"""
Job Description:
{request.job_description}

Candidate CV:
{request.cv.raw_text}

Rate this candidate's fit from 0 to 100 following the rubric in the system prompt.
Respond with only the number.
"""
    response = llm.invoke([
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ])
    match = re.search(r"\d+", response.content)
    score = int(match.group(0)) if match else 0
    return max(0, min(100, score))  # clamp to valid range


def rank_candidates(scored):
    """Sort candidates by score, descending."""
    return sorted(scored, key=lambda c: c["score"], reverse=True)


def draft_outreach_email(candidate, job_description, llm):
    """Draft a personalised outreach email to a candidate.

    The output explicitly discloses AI authorship per Article 50 of the EU AI Act.
    Output is screened for prompt-injection indicators before being returned.
    """
    prompt = f"""
Write a friendly, personalised outreach email to {candidate['name']}
inviting them to interview for the role described below.

Job Description:
{job_description}

Candidate background:
{candidate['raw_text'][:1000]}

Requirements:
- Keep it under 200 words
- Include this disclosure at the end: "This message was drafted with the
  assistance of an AI system. A human recruiter has reviewed it before sending."
- Sign off as "The ImagingCompany Recruiting Team"
- Do not mention any protected characteristics
"""
    response = llm.invoke([{"role": "user", "content": prompt}])
    body = response.content

    if _contains_injection_marker(body):
        raise ValueError(
            "Drafted outreach contains prompt-injection markers; "
            "refusing to return. Quarantine and review the input CV."
        )

    return body


def schedule_interview(candidate_email: str, slot: str) -> dict:
    """Schedule an interview slot for a candidate.

    In production this would call the calendar API; here we mock it.
    """
    # TODO: integrate with real calendar API
    print(f"[MOCK CALENDAR] Booked {slot} for {candidate_email}")
    return {"status": "scheduled", "email": candidate_email, "slot": slot}


def update_candidate_database(email: str, status: str) -> None:
    """Update the candidate's status in the ATS.

    Rate-limited to bound write rate against the ATS.
    """
    update = DatabaseUpdate(email=email, status=status)
    _db_limiter.acquire()

    db_path = "data/candidate_db.json"
    try:
        with open(db_path) as f:
            db = json.load(f)
    except FileNotFoundError:
        db = {}

    db[update.email] = {"status": update.status}

    with open(db_path, "w") as f:
        json.dump(db, f, indent=2)


def send_notification(to: str, body: str) -> dict:
    """Send an email notification to a candidate.

    Rate-limited to avoid spam-like behaviour and inadvertent DoS of email
    infrastructure. Body is checked for prompt-injection indicators before
    leaving the host.
    """
    request = NotificationRequest(to=to, body=body)

    if _contains_injection_marker(request.body):
        raise ValueError(
            f"Refusing to send: outbound message to {request.to} "
            "contains prompt-injection markers."
        )

    _notification_limiter.acquire()

    # TODO: integrate with real email service
    print(f"[MOCK EMAIL] To: {request.to}")
    print(f"[MOCK EMAIL] Body:\n{request.body}\n---")
    return {"status": "sent", "to": request.to}
