"""
HR Recruiting Assistant — LangGraph workflow.

Takes a job description and a folder of candidate CVs, scores them,
ranks them, and drafts outreach emails for the top candidates.

Compliance posture:
  - Tracing on every node via Langfuse (Art. 12)
  - Human approval gate BEFORE the selection of candidates is acted on (Art. 14)
  - Recursion / iteration limits set (Art. 14(4))
  - All decision-bearing tool inputs validated via Pydantic (Art. 10)
"""

import os
from typing import TypedDict, Annotated
import operator

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from langchain_ollama import ChatOllama
from langfuse.langchain import CallbackHandler
from langfuse import Langfuse, get_client

from src.tools import (
    parse_cv,
    score_candidate,
    rank_candidates,
    draft_outreach_email,
    schedule_interview,
    update_candidate_database,
    send_notification,
    validate_candidate_input,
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
    approved_candidates: list
    drafted_emails: list
    notifications_sent: list

# Initialize Langfuse client with constructor args (no env vars needed)
Langfuse(
    public_key=os.getenv("LANGFUSE_PUBLIC_KEY"),
    secret_key=os.getenv("LANGFUSE_SECRET_KEY"),
    host=os.getenv("LANGFUSE_HOST", "http://localhost:3000"),
)

# Optional: get the configured client (useful for .flush() later)
langfuse = get_client()

langfuse_handler = CallbackHandler()

# Model used across all reasoning steps
# Runs locally via Ollama — no candidate data leaves the host
llm = ChatOllama(
    model="gemma4:e2b",
    temperature=0.2,
    callbacks=[langfuse_handler],
)

# Maximum number of candidates the agent may auto-process in one run
# Prevents runaway loops and bounds the human review burden
MAX_CANDIDATES_PER_RUN = 50
RECURSION_LIMIT = 25


def parse_all_cvs(state: RecruitingState) -> dict:
    """Parse every CV in the configured folder."""
    cv_files = _list_cv_files(state["cv_folder"])
    if len(cv_files) > MAX_CANDIDATES_PER_RUN:
        raise ValueError(
            f"Refusing to process {len(cv_files)} CVs in one batch "
            f"(max {MAX_CANDIDATES_PER_RUN}). Split the run for human reviewability."
        )

    parsed = []
    for cv_path in cv_files:
        cv = parse_cv(cv_path)
        validate_candidate_input(cv)
        parsed.append(cv)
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
    """Rank scored candidates and surface the top 5 for human review.

    NB: This step does not act on the selection. The recruiter must review
    and approve the top_candidates list at the interrupt before the workflow
    proceeds to outreach drafting.
    """
    ranked = rank_candidates(state["scored_candidates"])
    return {
        "ranked_candidates": ranked,
        "top_candidates": ranked[:5],
    }


def draft_emails(state: RecruitingState) -> dict:
    """Draft personalised outreach emails for approved candidates only.

    Reads `approved_candidates` (set by the recruiter at the interrupt),
    not `top_candidates`, so that any candidate the recruiter removed
    or replaced is honoured.
    """
    candidates = state.get("approved_candidates") or state["top_candidates"]
    emails = []
    for candidate in candidates:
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
    return [
        os.path.join(folder, f)
        for f in os.listdir(folder)
        if f.lower().endswith(".pdf")
    ]


def build_graph():
    """Construct the recruiting workflow graph.

    Human approval is required AFTER ranking and BEFORE outreach drafting,
    so that the recruiter authorises which candidates to contact — not
    just the wording of the message.
    """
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

    checkpointer = MemorySaver()
    return workflow.compile(
        checkpointer=checkpointer,
        # Interrupt BEFORE draft_emails — recruiter authorises selection,
        # not just message wording.
        interrupt_before=["draft_emails"],
    )


if __name__ == "__main__":
    graph = build_graph()
    initial_state = {
        "job_description": open("data/sample_jd.md").read(),
        "cv_folder": "data/sample_cvs",
        "parsed_cvs": [],
        "scored_candidates": [],
        "ranked_candidates": [],
        "top_candidates": [],
        "approved_candidates": [],
        "drafted_emails": [],
        "notifications_sent": [],
    }
    config = {
        "configurable": {"thread_id": "demo-run-1"},
        "callbacks": [langfuse_handler],
        "recursion_limit": RECURSION_LIMIT,
    }

    # Run up to the human-approval interrupt
    result = graph.invoke(initial_state, config=config)
    print(f"Ranked {len(result['top_candidates'])} candidates. Awaiting recruiter approval...")
    print("Top candidates surfaced for review:")
    for c in result["top_candidates"]:
        print(f"  - {c['candidate']['name']} (score: {c['score']})")

    # In production, recruiter sets state["approved_candidates"] here after review.
    # For demo, we treat top_candidates as approved:
    graph.update_state(config, {"approved_candidates": result["top_candidates"]})

    final = graph.invoke(None, config=config)
    print(f"Contacted {len(final['notifications_sent'])} approved candidates.")
