# Instructions for Use — ImagingCompany HR Recruiting Assistant

This document describes the responsibilities of the **deployer** of the system. In ImagingCompany's case the provider and deployer are the same legal entity, but Article 13 of the EU AI Act requires that these obligations be documented separately.

**System version:** 1.0.0
**Audience:** ImagingCompany HR operations, IT operations, compliance.

## 1. Intended use and limits

The system is for **decision support in candidate shortlisting**. It MUST NOT be used to:

- Make final hiring decisions.
- Reject candidates without human review.
- Score candidates against criteria not in the job description.
- Score candidates from data sources other than CVs (e.g. social media, photographs).
- Operate on candidates outside Germany without prior legal review.

## 2. Required operational setup

Before first run:

1. Confirm the ImagingCompany privacy notice for applicants discloses use of this system.
2. Configure Ollama and Langfuse per `README.md`.
3. Confirm the recruiter who will perform approvals has completed the system training (course HR-AI-2026-01).
4. Confirm Langfuse retention is set to 6 months and access RBAC is in place.

## 3. Required monitoring

Recruiters must:

- Review the AI's score and reasoning for every candidate in the top 5 before approving.
- Override at least 5% of selections on average (this is the canary metric for automation bias — see `RISK_REGISTER.md` R-5).
- Report any score that seems inconsistent with the candidate's CV to `hr-tech@ImagingCompany.example.com`.

Compliance must:

- Receive monthly bias-audit re-run summaries.
- Receive quarterly recruiter-override-rate reports.
- Be notified before any prompt or model change.

## 4. When NOT to use the system

The system should be paused if:

- The bias-audit monthly re-run shows any metric outside tolerance.
- The base model is updated and the accuracy benchmark has not been re-run.
- An incident has been reported and not yet investigated.
- The role being recruited for falls outside the evaluation corpus scope (see `DATASHEET.md`).

## 5. Secrets and credential management

All secrets are managed via ImagingCompany Vault. The system reads from environment variables that are populated by Vault Agent at runtime. **No secret may be committed to the repo, including in `.env.example`.**

If you find a secret committed (even in a comment), report immediately to `security@ImagingCompany.example.com` and rotate the credential.

## 6. Observability access policy

Langfuse traces contain candidate data. Access is restricted to:

- HR Tech engineers (debugging and operations).
- HR Compliance officers (audit and review).
- DPO Office (on request).

Traces must not be exported off the Langfuse instance. Bulk export requires DPO approval.

## 7. Incident reporting

Material incidents (serious adverse impact on candidates, suspected bias, system errors causing wrongful rejections) must be reported to:

- `hr-tech@ImagingCompany.example.com` (technical investigation)
- `dpo@ImagingCompany.example.com` (compliance)
- The AI Office per Article 73 if the incident meets the reporting threshold.

## 8. Decommissioning

If the system is to be retired:

- Final bias-audit run and report archived.
- All in-flight scoring runs allowed to complete (no abrupt termination mid-batch).
- Langfuse trace retention extended to 5 years post-decommission per Annex IV §6.
- Candidate database remains the system of record per existing HR retention policy.
