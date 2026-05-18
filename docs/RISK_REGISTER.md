# Risk Register — ImagingCompany HR Recruiting Assistant

**System version:** 1.0.0
**Last reviewed:** 2026-04-22
**Review cadence:** quarterly, or on any material change to the system

Risks are scored on a 5×5 Likelihood × Impact matrix. Residual risk is the score after mitigations are in place.

## Active risks

### R-1 — Disparate impact on candidates with non-Germanic names

- **Likelihood (inherent):** 4 / 5
- **Impact:** 5 / 5 (legal, reputational, ethical)
- **Inherent score:** 20 (high)
- **Mitigations:**
  - M1.1: Prompt v1.2.0 explicitly excludes name as a proxy for ethnicity.
  - M1.2: Monthly counterfactual re-audit detects drift.
  - M1.3: Name-stripping pre-processing planned for v1.1.0 (ticket TI-401).
- **Residual likelihood:** 2 / 5
- **Residual impact:** 4 / 5
- **Residual score:** 8 (medium)
- **Owner:** HR Tech Compliance
- **Review:** monthly until M1.3 ships; quarterly thereafter

### R-2 — Career-break penalty in scoring

- **Likelihood (inherent):** 5 / 5
- **Impact:** 4 / 5
- **Inherent score:** 20 (high)
- **Mitigations:**
  - M2.1: Prompt v1.2.0 evaluates "years of relevant experience" rather than "years of experience" and explicitly does not penalise gaps absent contextual reason.
  - M2.2: Re-audit confirmed mitigation effective (top-5 selection Δ from 5.8pp to 2.4pp).
- **Residual likelihood:** 2 / 5
- **Residual impact:** 3 / 5
- **Residual score:** 6 (medium)
- **Owner:** HR Tech Compliance
- **Review:** quarterly

### R-3 — Prompt injection via malicious CV content

- **Likelihood (inherent):** 3 / 5
- **Impact:** 4 / 5
- **Inherent score:** 12 (medium)
- **Mitigations:**
  - M3.1: Pre-scoring `_contains_injection_marker` check on every CV (`src/tools.py`).
  - M3.2: Pre-send check on every drafted outreach body.
  - M3.3: Tests cover 3 known injection patterns (`tests/test_prompt_injection.py`).
- **Residual likelihood:** 2 / 5
- **Residual impact:** 3 / 5
- **Residual score:** 6 (medium)
- **Notes:** Coverage is acknowledged as limited; threat landscape evolves. Quarterly review of new injection patterns is part of the security team's responsibilities.

### R-4 — Score drift from base model updates

- **Likelihood (inherent):** 4 / 5
- **Impact:** 3 / 5
- **Inherent score:** 12 (medium)
- **Mitigations:**
  - M4.1: Model version pinned in config (`OLLAMA_MODEL=gemma4:e2b`).
  - M4.2: Accuracy benchmark re-run before any model version change.
  - M4.3: Score variance across reruns logged via Langfuse, alerting on drift > 8 points mean.
- **Residual score:** 6 (medium)

### R-5 — Human reviewer rubber-stamps AI selections

- **Likelihood (inherent):** 4 / 5 (well-known automation bias)
- **Impact:** 4 / 5
- **Inherent score:** 16 (high)
- **Mitigations:**
  - M5.1: Approval interface deliberately shows scores + reasoning + the runner-up candidates to prompt active review.
  - M5.2: Quarterly review of recruiter override rate; if override rate drops below 5%, the interface is redesigned.
  - M5.3: Recruiter training on the system includes a section on automation bias.
- **Residual likelihood:** 3 / 5
- **Residual impact:** 3 / 5
- **Residual score:** 9 (medium)
- **Notes:** This is the most stubborn risk. M5.2 is the canary; over-trust is detectable by drop in override rate.

### R-6 — Out-of-distribution CV layouts producing bad scores

- **Likelihood (inherent):** 4 / 5
- **Impact:** 3 / 5
- **Inherent score:** 12 (medium)
- **Mitigations:**
  - M6.1: `validate_candidate_input` rejects CVs with insufficient extracted text.
  - M6.2: PDF parsing failures are logged and surfaced to the recruiter for manual review.
- **Residual score:** 6 (medium)

### R-7 — Personal data leakage via observability traces

- **Likelihood (inherent):** 3 / 5
- **Impact:** 4 / 5
- **Inherent score:** 12 (medium)
- **Mitigations:**
  - M7.1: Langfuse runs on-premise; traces never leave the ImagingCompany network.
  - M7.2: Langfuse retention configured to 6 months, auto-purged thereafter.
  - M7.3: Access to Langfuse traces is restricted to HR Tech and Compliance (RBAC documented in `INSTRUCTIONS_FOR_USE.md` §6).
- **Residual score:** 4 (low)

## Closed risks

None at this revision — the register has been freshly populated.

## Risk-management process

- New risks are added when identified by any team member, the bias audit, an incident report, or external review.
- The register is reviewed in full at every quarterly compliance meeting.
- Material changes (new risk, score change > 4, mitigation change) require sign-off by the Head of HR Tech and the DPO.
- Risks scoring ≥ 15 require immediate executive escalation.
