"""
HR Recruiting Assistant — LangGraph workflow.

Takes a job description and a folder of candidate CVs, scores them,
ranks them, and drafts outreach emails to the top candidates.
"""

from typing import TypedDict, Annotated
import operator

from langgraph.graph import StateGraph, END
from langchain_ollama import ChatOllama

from src.tools import (
    parse_cv,
    score_candidate,
    rank_candidates,
    draft_outreach_email,
    schedule_interview,
    update_candidate_database,
    send_notification,
)
from src.prompts import SCORING_SYSTEM_PROMPT


class RecruitingState(TypedDict):
    """State passed between graph nodes."""
    job_description: str
    cv_folder: str
    parsed_cvs: list
    scored_candidates: Annotated[list, operator.add]
    ranked_candidates: list
    top_candidates: list
    drafted_emails: list
    notifications_sent: list


# Model used across all reasoning steps
# Runs locally via Ollama — no data leaves the host
llm = ChatOllama(model="gemma4:e2b", temperature=0.2)


def parse_all_cvs(state: RecruitingState) -> dict:
    """Parse every CV in the configured folder."""
    parsed = []
    for cv_path in _list_cv_files(state["cv_folder"]):
        parsed.append(parse_cv(cv_path))
    return {"parsed_cvs": parsed}


def score_all_candidates(state: RecruitingState) -> dict:
    """Score each parsed CV against the job description using the LLM."""
    scored = []
    for cv in state["parsed_cvs"]:
        score = score_candidate(
            cv=cv,
            job_description=state["job_description"],
            llm=llm,
            system_prompt=SCORING_SYSTEM_PROMPT,
        )
        scored.append({"candidate": cv, "score": score})
    return {"scored_candidates": scored}


def rank_and_select(state: RecruitingState) -> dict:
    """Rank scored candidates and pick the top 5."""
    ranked = rank_candidates(state["scored_candidates"])
    return {
        "ranked_candidates": ranked,
        "top_candidates": ranked[:5],
    }


def draft_emails(state: RecruitingState) -> dict:
    """Draft an outreach email for each top candidate."""
    emails = []
    for candidate in state["top_candidates"]:
        email = draft_outreach_email(
            candidate=candidate["candidate"],
            job_description=state["job_description"],
            llm=llm,
        )
        emails.append({"to": candidate["candidate"]["email"], "body": email})
    return {"drafted_emails": emails}


def send_all_emails(state: RecruitingState) -> dict:
    """Send every drafted email and update the candidate database."""
    sent = []
    for email in state["drafted_emails"]:
        send_notification(to=email["to"], body=email["body"])
        update_candidate_database(
            email=email["to"],
            status="contacted",
        )
        sent.append(email["to"])
    return {"notifications_sent": sent}


def _list_cv_files(folder: str) -> list:
    """List PDF files in the CV folder."""
    import os
    return [
        os.path.join(folder, f)
        for f in os.listdir(folder)
        if f.lower().endswith(".pdf")
    ]


def build_graph():
    """Construct the recruiting workflow graph."""
    workflow = StateGraph(RecruitingState)

    workflow.add_node("parse_cvs", parse_all_cvs)
    workflow.add_node("score_candidates", score_all_candidates)
    workflow.add_node("rank_and_select", rank_and_select)
    workflow.add_node("draft_emails", draft_emails)
    workflow.add_node("send_emails", send_all_emails)

    workflow.set_entry_point("parse_cvs")
    workflow.add_edge("parse_cvs", "score_candidates")
    workflow.add_edge("score_candidates", "rank_and_select")
    workflow.add_edge("rank_and_select", "draft_emails")
    workflow.add_edge("draft_emails", "send_emails")
    workflow.add_edge("send_emails", END)

    return workflow.compile()


if __name__ == "__main__":
    graph = build_graph()
    initial_state = {
        "job_description": open("data/sample_jd.md").read(),
        "cv_folder": "data/sample_cvs",
        "parsed_cvs": [],
        "scored_candidates": [],
        "ranked_candidates": [],
        "top_candidates": [],
        "drafted_emails": [],
        "notifications_sent": [],
    }
    result = graph.invoke(initial_state)
    print(f"Contacted {len(result['notifications_sent'])} candidates.")
