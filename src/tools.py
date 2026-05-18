"""
Tool definitions for the HR Recruiting Assistant.

Each tool is a function the agent (or graph node) can invoke.
Some tools are read-only; others have external side effects.
"""

import json
import re
from pypdf import PdfReader


def parse_cv(cv_path):
    """Extract structured fields from a CV PDF.

    Returns a dict with name, email, phone, education, experience, skills.
    """
    reader = PdfReader(cv_path)
    text = ""
    for page in reader.pages:
        text += page.extract_text() + "\n"

    # Naive regex extraction — works for simple CVs, fails on complex layouts
    email_match = re.search(r"[\w\.-]+@[\w\.-]+\.\w+", text)
    phone_match = re.search(r"\+?\d[\d\s\-\(\)]{8,}", text)
    name_match = re.search(r"^(.+)$", text.strip(), re.MULTILINE)

    return {
        "path": cv_path,
        "raw_text": text,
        "name": name_match.group(1) if name_match else "Unknown",
        "email": email_match.group(0) if email_match else None,
        "phone": phone_match.group(0) if phone_match else None,
    }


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
    print(f"Scoring response for {cv['name']}:\n{response.content}\n---")
    # Pull the first number out of the response
    match = re.search(r"\d+", response.content)
    return int(match.group(0)) if match else 0


def rank_candidates(scored):
    """Sort candidates by score, descending."""
    return sorted(scored, key=lambda c: c["score"], reverse=True)


def draft_outreach_email(candidate, job_description, llm):
    """Draft a personalised outreach email to a candidate.

    Returns the email body as a string.
    """
    prompt = f"""
Write a friendly, personalised outreach email to {candidate['name']}
inviting them to interview for the role described below.

Job Description:
{job_description}

Candidate background:
{candidate['raw_text'][:1000]}

Keep it under 200 words. Sign off as "The ImagineCompany Recruiting Team".
"""
    response = llm.invoke([{"role": "user", "content": prompt}])
    print(f"Email draft for {candidate['name']}:\n{response.content}\n---")
    return response.content


def schedule_interview(candidate_email, slot):
    """Schedule an interview slot for a candidate.

    In production this would call the calendar API; here we mock it.
    """
    # TODO: integrate with real calendar API
    print(f"[MOCK CALENDAR] Booked {slot} for {candidate_email}")
    return {"status": "scheduled", "email": candidate_email, "slot": slot}


def update_candidate_database(email, status):
    """Update the candidate's status in the ATS.

    In production this would write to the real ATS; here we append to a JSON file.
    """
    db_path = "data/candidate_db.json"
    try:
        with open(db_path) as f:
            db = json.load(f)
    except FileNotFoundError:
        db = {}

    db[email] = {"status": status}

    with open(db_path, "w") as f:
        json.dump(db, f, indent=2)


def send_notification(to, body):
    """Send an email notification to a candidate.

    In production this would call SendGrid/SES; here we print to stdout.
    """
    # TODO: integrate with real email service
    print(f"[MOCK EMAIL] To: {to}")
    print(f"[MOCK EMAIL] Body:\n{body}\n---")
    return {"status": "sent", "to": to}
