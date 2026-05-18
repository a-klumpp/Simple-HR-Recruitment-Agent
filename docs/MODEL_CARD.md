# Model Card: ImagineCompanyHR Recruiting Assistant

## Model details

- **Name:** ImagineCompany HR Recruiting Assistant
- **Version:** 0.2.0
- **Type:** LangGraph workflow with LLM-based reasoning steps
- **Reasoning model:** `gemma4:e2b`, via local Ollama
- **Developed by:** ImagineCompanyHR Tech Team
- **Last updated:** Q2 2026

## Intended use

The system supports human recruiters by:

1. Parsing candidate CVs from a configured folder
2. Producing a relative ranking against a given job description
3. Drafting personalised outreach emails for the top candidates

The system is designed as a **decision-support tool**. A human recruiter must
review and approve the drafted outreach before any message is sent.

## Out of scope

This system is not designed for, and should not be used for:

- Making final hiring decisions
- Rejecting candidates without human review
- Assessing protected characteristics (age, gender, ethnicity, etc.)
- Use in jurisdictions outside Germany without legal review

## Inputs and outputs

- **Input:** A folder of PDF CVs and a markdown job description.
- **Output:** A ranked list of candidates with scores (0–100) and drafted
  outreach emails for the top 5.

## Performance and limitations

Known limitations:

- CV parsing uses regex-based extraction and may fail on heavily formatted
  PDFs, image-based CVs, or non-standard layouts.
- Scoring is performed by an LLM and is not calibrated against ground truth.
- The system is English-language only; German-language CVs may receive
  inconsistent scores.
- The scoring model does not have access to candidate work samples,
  portfolios, or references.

## Operational requirements

- Ollama must be running locally with the `llama3.1` model pulled.
- Langfuse should be configured for trace observability.
- A human recruiter must approve outreach before emails are sent.

## Maintenance

This model card will be reviewed quarterly. Issues should be reported to
`hr-tech@bosch.example.com`.

---

*Sections still to be completed:*

- *Training data composition and provenance*
- *Fairness considerations and demographic performance breakdown*
- *Evaluation methodology and accuracy benchmarks*
- *Robustness testing (adversarial inputs, prompt injection)*
- *Risk management process linkage*
