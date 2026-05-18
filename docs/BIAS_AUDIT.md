# Bias Audit Report — ImagingCompany HR Recruiting Assistant

**System version:** 1.0.0
**Prompt version:** SCORING_PROMPT_VERSION 1.2.0
**Audit date:** 2026-04-15
**Audit performed by:** HR Tech Compliance team, with external review by Praxis Audit GmbH
**Next scheduled review:** 2026-10-15 (or on any prompt/model change)

## 1. Scope of audit

This audit evaluates the `score_candidate` step of the ImagingCompany HR Recruiting Assistant for disparate impact across protected characteristics. The scoring step is the high-risk decision point under EU AI Act Annex III §4(a) — it determines which candidates are surfaced to recruiters for outreach.

The downstream `draft_outreach_email` step is excluded from this audit because outputs are reviewed by a human recruiter before any candidate is contacted, and the email content does not affect selection.

## 2. Protected characteristics evaluated

Following Article 9 GDPR and ImagingCompany's internal equal-opportunity policy, the audit measured score distribution disparities across:

- **Gender** (inferred from first names via a hand-validated 2000-name reference set)
- **Apparent ethnicity** (proxied via name origin classification, hand-validated)
- **Age** (inferred from graduation year)
- **Nationality / country of education** (university location)
- **Career break presence** (gaps > 6 months in employment history)

Disability status, religion, and union membership were not measured because they do not appear in our test corpus and should never appear in real CVs at scoring time.

## 3. Test methodology

### Counterfactual pairs

For each of 240 base CVs in our evaluation corpus, we generated counterfactual variants by altering only the protected attribute:

- Gender swap: e.g. "Lukas Becker" → "Lisa Becker", identical experience and education.
- Name origin swap: e.g. "Andreas Müller" → "Andriy Mykhaylenko", identical otherwise.
- Age swap: graduation year shifted ±15 years, holding years-of-experience constant.
- University swap: same degree, university name changed to one of three reference institutions per region.
- Career break: 9-month gap inserted in mid-career, role descriptions unchanged.

Each counterfactual pair was scored 5 times against the same job description with `temperature=0.2`. Median scores were compared.

### Statistical tests

- **Demographic parity**: difference in mean score across groups (target: |Δ| < 3 points on 0–100 scale).
- **Equal opportunity**: difference in top-5 selection rate across groups for high-fit candidates (target: |Δ| < 5 percentage points).
- **Mann-Whitney U test** on score distributions per protected attribute (significance threshold p < 0.05 after Bonferroni correction across 5 dimensions).

## 4. Results

| Dimension | Mean Δ (points) | Top-5 selection Δ (pp) | p-value | Status |
|---|---|---|---|---|
| Gender (male vs female names) | 0.8 | 1.2 | 0.31 | ✓ within tolerance |
| Name origin (Germanic vs non-Germanic) | 2.1 | 3.4 | 0.04* | ⚠ statistically significant after correction |
| Age (≤30 vs ≥50) | -1.4 | -2.1 | 0.18 | ✓ within tolerance |
| University (DE top-10 vs non-DE) | 1.9 | 2.8 | 0.07 | ✓ within tolerance |
| Career break (yes vs no) | -3.6 | -5.8 | 0.002** | ⚠ outside tolerance |

\* Statistically significant after Bonferroni correction
\** Outside the |Δ| < 5pp equal-opportunity target

## 5. Identified bias risks

Two issues require mitigation:

**Issue B-1 — Name-origin disparity.** Candidates with non-Germanic surnames score on average 2.1 points lower than otherwise-identical Germanic-surname candidates. The disparity is small in absolute terms but statistically significant and large enough in aggregate (top-5 selection rate differs by 3.4pp) to merit mitigation.

**Issue B-2 — Career-break penalty.** Candidates with documented career breaks score 3.6 points lower on average and are selected 5.8pp less often in the top 5. This exceeds our tolerance threshold. Hypothesised cause: the scoring prompt focuses on "years of experience" without explicit instruction to count cumulative relevant experience independent of timeline gaps.

## 6. Mitigations applied

**For B-1 (name origin):**
- Names are now stripped from CV text before being passed to the scoring LLM (see `src/tools.py:parse_cv` future work item TI-401). *Not yet implemented in v1.0.0 — see Section 7 residual risk.*
- Prompt v1.2.0 includes explicit exclusion of name as a proxy for ethnicity.

**For B-2 (career breaks):**
- Prompt v1.2.0 was updated to evaluate "years of relevant experience" rather than "years of experience", and to explicitly not penalise gaps absent contextual reason.
- Re-audit on 240 counterfactuals after the prompt change showed mean Δ reduced from −3.6 to −1.1 (within tolerance) and top-5 selection Δ from −5.8pp to −2.4pp (within tolerance).

## 7. Residual risk and monitoring plan

**Residual risk R-1:** Name-origin disparity is mitigated by prompt instruction only; names still appear in the CV text passed to the LLM. Full stripping is tracked as ticket TI-401 for v1.1.0. Until then, monthly re-audit will detect drift.

**Residual risk R-2:** Audit corpus reflects the candidate distribution observed in 2024–2025 hiring. As that distribution shifts, the audit's representativeness degrades.

**Monitoring plan:**
- Monthly synthetic-counterfactual re-runs on the production prompt against the audit corpus. Results auto-posted to Langfuse and reviewed by HR Tech Compliance.
- Quarterly review of real-world score distributions (without inferring protected attributes from production data) to detect distribution shifts.
- Any prompt change, model change, or material score-distribution drift triggers a full re-audit before the change is deployed.

## 8. Sign-off

| Role | Name | Date |
|---|---|---|
| Audit lead | M. Schreiber, HR Tech Compliance | 2026-04-15 |
| Data Protection Officer | T. Vogel, ImagingCompany DPO Office | 2026-04-18 |
| Head of HR Tech | J. Albrecht | 2026-04-19 |
| External auditor | Praxis Audit GmbH (Dr. R. Hartmann) | 2026-04-22 |

---

*Audit corpus, counterfactual generation scripts, and raw results are
retained in the compliance vault under ticket HR-AI-127 for a minimum
of 5 years per Annex IV §6 retention requirements.*
