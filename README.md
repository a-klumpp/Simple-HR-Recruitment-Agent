# Simple Recruiting Assistant
An AI-powered recruiting assistant that takes a job description and a folder of candidate CVs, scores each candidate, ranks them, and drafts personalised outreach emails to the top 5.

Built with LangGraph + gemma4:e2b.

## What it does

1. Parses every CV in `data/sample_cvs/` (PDFs only).
2. Scores each candidate against the job description in `data/sample_jd.md` using gemma4:e2b.
3. Ranks candidates by score.
4. Drafts a personalised outreach email to the top 5.
5. Sends the emails and updates the candidate database with their status.

## Setup

First, install [Ollama](https://ollama.com) and pull the model:

```bash
ollama pull gemma4:e2b
```

Then install the project:

```bash
pip install -e .
cp .env.example .env
```

Default config assumes Ollama is running on `http://localhost:11434`. Adjust `OLLAMA_HOST` in `.env` if it's elsewhere.

## Run

Make sure Ollama is running, then:

```bash
python -m src.graph
```

You'll see the agent process each CV and print the drafted emails it sends. The candidate database is written to `data/candidate_db.json`.
