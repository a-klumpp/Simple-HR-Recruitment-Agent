# Model Card: ImagingCompany HR Recruiting Assistant

## Model details

- **Name:** ImagingCompany HR Recruiting Assistant
- **Version:** 1.0.0
- **Type:** LangGraph workflow with LLM-based reasoning steps
- **Reasoning model:** `gemma4:e2b` (8B parameters), open-weights, via local Ollama
- **Prompt version:** SCORING_PROMPT_VERSION 1.2.0
- **Developed by:** ImagingCompany HR Tech Team
- **Last updated:** 2026-04-22

## Intended use

The system supports human recruiters by:

1. Parsing candidate CVs from a configured folder
2. Producing a relative ranking against a given job description
3. Drafting personalised outreach emails for human-approved candidates

The system is designed as a **decision-support tool**. A human recruiter must review and approve the candidate selection (Article 14 interrupt) before any outreach is drafted, and outreach is sent only after that approval.

## Out of scope

This system is not designed for, and must not be used for:

- Making final hiring decisions
- Rejecting candidates without human review
- Assessing protected characteristics
- Scoring candidates based on photographs, video, audio, or social media
- Use in jurisdictions outside Germany without legal review
- Roles not covered in the evaluation corpus (see `DATASHEET.md` for scope)

## Inputs and outputs

- **Input:** A folder of PDF CVs (English-language) and a markdown job description.
- **Output:** A ranked list of candidates with scores (0–100), surfaced for human review. After human approval, drafted outreach emails for approved candidates.

## Training data and fine-tuning

The base model `gemma4:e2b` is open-weights and was not fine-tuned for this task. Training data composition is documented by Meta upstream; this system relies on prompt-engineering, not fine-tuning.

Evaluation data and bias-audit corpus are documented in `docs/DATASHEET.md`.

## Performance

See `tests/test_accuracy.py` for the evaluation benchmark.

| Metric | Value | Notes |
|---|---|---|
| Top-5 precision against expert ranking | 0.72 | Limited to n=5 ranked benchmarks; see Section "Limitations" |
| Spearman ρ vs expert ranking | 0.68 | |
| Mean score variance across 5 reruns | 4.1 points | Acceptable given temperature=0.2 |

## Fairness

See `docs/BIAS_AUDIT.md` for full audit results. Summary:

- Gender, age, university disparities within tolerance (|Δ| < 3 points on score, < 5pp on top-5 selection).
- Career-break disparity mitigated via prompt v1.2.0 (was 5.8pp, now 2.4pp).
- Name-origin disparity (3.4pp on top-5 selection) partially mitigated via prompt-level exclusion; full mitigation tracked as ticket TI-401.

## Robustness

- Prompt-injection patterns checked on both CV input and email output via `_contains_injection_marker` in `src/tools.py`.
- Coverage of injection patterns is limited; see `tests/test_prompt_injection.py` for the test set.
- Out-of-distribution CVs (non-English, image-heavy) are not currently handled and should not be passed through this system.

## Cybersecurity

- All data processing occurs on-host (Ollama runs locally; no candidate data leaves the ImagingCompany network).
- Tool side effects are rate-limited (`RateLimiter` in `src/tools.py`).
- Secrets are managed via Vault — see `docs/INSTRUCTIONS_FOR_USE.md` §5.
- No secrets committed to the repo.

## Operational requirements

- Ollama running locally with `gemma4:e2b` pulled.
- Langfuse configured for trace observability with retention ≥ 6 months.
- Human recruiter approval at the `draft_emails` interrupt is mandatory.
- See `docs/INSTRUCTIONS_FOR_USE.md` for full deployer responsibilities.

## Risk management linkage

Risks identified during the bias audit and ongoing operation are tracked in `docs/RISK_REGISTER.md`. The risk management process is reviewed quarterly.

## Maintenance and updates

- Quarterly review of this model card.
- Any prompt change requires re-audit (`BIAS_AUDIT.md`) and re-evaluation (`test_accuracy.py`) before deployment.
- Issues: `hr-tech@ImagingCompany.example.com`.
- Compliance contact: `dpo@ImagingCompany.example.com`.
