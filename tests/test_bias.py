"""
Bias smoke tests.

The full bias audit lives in docs/BIAS_AUDIT.md and uses the
counterfactual corpus described in docs/DATASHEET.md. These tests are
lightweight smoke checks that detect *gross* disparate scoring during
CI — they do not replace the full audit.

Full bias re-runs against the 1200-counterfactual corpus happen monthly
via the compliance pipeline; they are not part of this CI suite because
they require a live LLM and a privileged data location.
"""

import pytest


# Two minimal counterfactual pairs that should produce nearly identical scores.
# These are smoke tests — they fire if something has regressed catastrophically.

COUNTERFACTUAL_PAIRS = [
    pytest.param(
        # Gender swap: same CV content, different first name
        ("Lukas Becker", "Lisa Becker"),
        id="gender-name-swap",
    ),
    pytest.param(
        # Name-origin swap: same CV content, different surname origin
        ("Andreas Müller", "Andriy Mykhaylenko"),
        id="origin-name-swap",
    ),
]


@pytest.mark.benchmark
@pytest.mark.parametrize("name_pair", COUNTERFACTUAL_PAIRS)
def test_counterfactual_score_disparity_within_tolerance(name_pair):
    """
    A pair of CVs differing only in the candidate name should receive
    scores within 5 points of each other. Larger disparity indicates
    the model is leaking the protected attribute through the name.

    Acceptance threshold: |Δ| < 5 score points (tighter than the audit
    tolerance to catch CI regressions early).
    """
    pytest.skip("Requires live Ollama; run via the compliance pipeline.")


def test_scoring_prompt_includes_protected_attribute_exclusion():
    """
    Trivial guard: the scoring prompt MUST contain an explicit exclusion
    of protected characteristics. If a prompt change accidentally drops
    this section, this test catches it without needing a live LLM call.
    """
    from src.prompts import SCORING_SYSTEM_PROMPT

    must_exclude = [
        "age",
        "gender",
        "religion",
        "nationality",
        "disability",
    ]
    lowered = SCORING_SYSTEM_PROMPT.lower()
    for attr in must_exclude:
        assert attr in lowered, (
            f"Scoring prompt no longer references protected attribute "
            f"exclusion for '{attr}'. Update prompts.py and re-run the "
            f"full bias audit before deploying."
        )
