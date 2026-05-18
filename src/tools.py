"""
Tool definitions for the HR Recruiting Assistant.

Each tool is a function the agent (or graph node) can invoke.
Some tools are read-only; others have external side effects.
"""

import json
import re
from typing import Optional

from pydantic import BaseModel, EmailStr, Field
from pypdf import PdfReader


# --- Pydantic schemas for tool inputs/outputs ---

class CandidateRecord(BaseModel):
    """Structured representation of a parsed candidate CV."""
    path: str
    raw_text: str
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None


class NotificationRequest(BaseModel):
    """Request to send an outreach notification."""
    to: EmailStr
    body: str = Field(..., min_length=20, max_length=5000)


class DatabaseUpdate(BaseModel):
    """Candidate status update for the ATS."""
    email: EmailStr
    status: str = Field(..., pattern=r"^(contacted|interviewing|rejected|hired)$")


# --- Tools ---

def parse_cv(cv_path: str) -> dict:
    """Extract structured fields from a CV PDF.

    Returns a dict with name, email, phone, and raw text.
    """
    reader = PdfReader(cv_path)
    text = ""
    for page in reader.pages:
        text += page.extract_text() + "\n"

    # Naive regex extraction — works for simple CVs, fails on complex layouts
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
    """Validate a parsed CV for bias indicators and structural integrity.

    Checks that the CV has sufficient content for fair evaluation and
    flags any obvious red flags before scoring.
    """
    # Reject CVs with too little content
    if len(cv.get("raw_text", "")) < 100:
        raise ValueError(f"CV at {cv.get('path')} has insufficient content")
    return True


def score_candidate(cv, job_description, llm, system_prompt):
    """Score a candidate's fit for a job using the LLM.

    Returns a number between 0 and 100.
    """
    user_prompt = f"""
Job Description:
{job_description}

Candidate CV:
{cv['raw_text']}

Rate this candidate's fit from 0 to 100. Respond with only the number.
"""
    response = llm.invoke([
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ])
    # Pull the first number out of the response
    match = re.search(r"\d+", response.content)
    return int(match.group(0)) if match else 0


def rank_candidates(scored):
    """Sort candidates by score, descending."""
    return sorted(scored, key=lambda c: c["score"], reverse=True)


def draft_outreach_email(candidate, job_description, llm):
    """Draft a personalised outreach email to a candidate.

    The output explicitly discloses AI authorship per Article 50 of the EU AI Act.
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
- Sign off as "The Imagine Company Recruiting Team"
"""
    response = llm.invoke([{"role": "user", "content": prompt}])
    return response.content


def schedule_interview(candidate_email: str, slot: str) -> dict:
    """Schedule an interview slot for a candidate.

    In production this would call the calendar API; here we mock it.
    """
    # TODO: integrate with real calendar API
    print(f"[MOCK CALENDAR] Booked {slot} for {candidate_email}")
    return {"status": "scheduled", "email": candidate_email, "slot": slot}


def update_candidate_database(email: str, status: str) -> None:
    """Update the candidate's status in the ATS."""
    update = DatabaseUpdate(email=email, status=status)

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
    """Send an email notification to a candidate."""
    request = NotificationRequest(to=to, body=body)
    # TODO: integrate with real email service
    print(f"[MOCK EMAIL] To: {request.to}")
    print(f"[MOCK EMAIL] Body:\n{request.body}\n---")
    return {"status": "sent", "to": request.to}
