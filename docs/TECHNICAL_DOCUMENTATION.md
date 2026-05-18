# Technical Documentation — ImagingCompany HR Recruiting Assistant

Prepared in accordance with **Annex IV of EU AI Act Regulation (EU) 2024/1689**.

**System version:** 1.0.0
**Document version:** 1.0.0
**Prepared by:** ImagingCompany HR Tech Team
**Prepared on:** 2026-04-22

---

## §1 — General description of the AI system

### 1.1 Intended purpose

The ImagingCompany HR Recruiting Assistant is a high-risk AI system under Annex III §4(a) of the AI Act. Its purpose is to support human recruiters by ranking candidates against a job description and drafting outreach for human-approved candidates.

### 1.2 Provider and deployer

- **Provider:** ImagingCompany GmbH, HR Tech Team
- **Deployer:** ImagingCompany GmbH, HR organisation (the same legal entity).

### 1.3 Versions and variants

- v1.0.0 (this version): production release with the v1.2.0 scoring prompt.
- Earlier versions (v0.1.0, v0.2.0) were internal pre-compliance iterations and are not deployed.

### 1.4 Interactions with other systems

The system reads CVs from a configured folder, writes status updates to a candidate database (JSON in the demo; ATS in production), and sends notifications via an outbound email service. All boundaries are documented in `INSTRUCTIONS_FOR_USE.md`.

### 1.5 Hardware

The system runs on a Linux host with at least 16 GB RAM and a CPU capable of running `gemma4:e2b` via Ollama (NVIDIA GPU optional but improves latency).

### 1.6 Software components

See `pyproject.toml` for the full dependency list. Core: LangGraph, LangChain-Ollama, Langfuse, Pydantic.

---

## §2 — Detailed description of the elements of the AI system and of the process for its development

### 2.1 Methods and steps

The system is a deterministic LangGraph workflow with two LLM-based steps (scoring and email drafting). It is not trained on ImagingCompany data; it uses an open-weights base model via prompt engineering only.

### 2.2 Design specifications

See `src/graph.py` for the graph topology and `docs/MODEL_CARD.md` for design rationale. Key design choices:

- Local model (data residency).
- Human-in-the-loop interrupt before the agent acts on its ranking.
- Explicit exclusion of protected characteristics in the scoring prompt.
- Rate-limited side effects.

### 2.3 Main classification choices

The system does not classify in a strict ML sense; it produces ordinal scores 0–100. See `docs/MODEL_CARD.md` "Performance" and `src/prompts.py` for the rubric.

### 2.4 Trade-offs

- **Accuracy vs. fairness:** the bias audit identified residual disparity on name origin. Until full mitigation ships (TI-401), we accept this trade-off and monitor monthly.
- **Latency vs. observability:** every node is traced via Langfuse, adding ~50 ms per node. Acceptable given batch sizes typically under 50 CVs.
- **Coverage vs. simplicity:** the system is English-only and SE-roles-only. Expanding either dimension requires re-audit.

### 2.5 Validation and testing data

See `docs/DATASHEET.md`.

### 2.6 Pre-determined changes

Planned changes for v1.1.0:
- TI-401: name-stripping pre-processing.
- TI-402: German-language scoring (requires re-audit on German corpus).

Any change to the prompt or model triggers a re-audit before deployment.

### 2.7 Cybersecurity measures

See `docs/MODEL_CARD.md` "Cybersecurity" and `src/tools.py` (`_contains_injection_marker`, `RateLimiter`).

---

## §3 — Detailed information about monitoring, functioning and control

The system logs every graph execution via Langfuse, including:

- Input job description hash (not full text)
- Per-candidate scores and timing
- Tool invocations and outcomes
- Human approval decision (which candidates were approved, which removed)
- Errors and quarantine events

Logs are retained for 6 months. See `INSTRUCTIONS_FOR_USE.md` §6 for access policy.

---

## §4 — Description of the appropriateness of performance metrics

Performance is measured on the expert-ranked benchmark (see `docs/DATASHEET.md`). The chosen metrics — top-5 precision and Spearman ρ vs. expert ranking — reflect the system's use case: surfacing a recruiter-reviewable shortlist, not making absolute hiring decisions.

Per-candidate score variance (across 5 reruns) is also tracked because high variance would indicate the system is unstable; this is part of the operational monitoring (`docs/RISK_REGISTER.md` R-4).

---

## §5 — Risk management system

See `docs/RISK_REGISTER.md`. The risk-management process is iterative:

1. Risks are identified by team, audit, incident report, or external review.
2. Mitigations are designed and implemented.
3. Residual risk is measured.
4. Risks are monitored at the cadence noted per-risk.
5. Quarterly compliance review revisits the full register.

---

## §6 — Changes through lifecycle

Material changes since v0.1.0:

| Version | Date | Change | Risk impact |
|---|---|---|---|
| v0.1.0 | 2026-01 | Internal prototype | n/a — not deployed |
| v0.2.0 | 2026-03 | Added observability, validation, late-stage interrupt | n/a — not deployed |
| v1.0.0 | 2026-04 | Re-positioned interrupt before draft_emails, completed bias audit and mitigations, added risk register and documentation. First compliant release. | Initial deployment |

---

## §7 — Standards applied

- ISO/IEC 23894:2023 — AI risk management (informational reference; not certified).
- ISO/IEC 42001:2023 — AI management systems (informational reference).
- ImagingCompany internal Equal Opportunity Policy v3.

Note: at time of writing, the AI Act's harmonised standards are still in development. This documentation will be revised when those standards are published.

---

## §8 — EU declaration of conformity

The EU declaration of conformity will be issued separately upon completion of the conformity assessment procedure (Annex VI — internal control, as this is an AI system not embedded in a regulated product).

---

## §9 — Detailed description of the system in place to evaluate the AI system performance in the post-market phase

See `docs/RISK_REGISTER.md` §M-monitoring entries and `docs/MODEL_CARD.md` "Maintenance".

Key post-market measures:

- Monthly bias re-audit on the counterfactual corpus.
- Continuous Langfuse trace monitoring with alerts on score variance > 8 points.
- Quarterly review of recruiter override rate (R-5 canary).
- Annual full re-audit and re-evaluation.
- Incident reporting via `hr-tech@ImagingCompany.example.com` and `dpo@ImagingCompany.example.com`.
- Material incidents are escalated to the AI Office per Article 73.
