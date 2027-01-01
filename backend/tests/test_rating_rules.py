"""The pages show a rating before it is saved, so they hold a copy of the rules.

This test fails if the copy in frontend/src/lib/ratingRules.json differs from the code.
"""

import json
from pathlib import Path

from app.services.controls_effectiveness import aggregate_risk_ce, weaker
from app.services.inherent_risk import IMPACT_LABELS, INHERENT_MATRIX, LIKELIHOOD_LABELS, rate
from app.services.residual_risk import RESIDUAL_MATRIX

RULES = Path(__file__).parents[2] / "frontend" / "src" / "lib" / "ratingRules.json"


def test_the_pages_use_the_same_rules():
    assert json.loads(RULES.read_text(encoding="utf-8")) == {
        "likelihood": LIKELIHOOD_LABELS,
        "levels": IMPACT_LABELS,
        "inherentByImpactThenLikelihood": INHERENT_MATRIX,
        "residualByControlThenInherent": RESIDUAL_MATRIX,
    }


def test_a_control_is_as_good_as_its_weaker_side():
    assert weaker("Effective", "Ineffective") == "Ineffective"
    assert weaker("Moderately Effective", "Effective") == "Moderately Effective"


def test_an_unrated_control_does_not_hide_an_ineffective_one():
    controls = [{"overall_effectiveness": None}, {"overall_effectiveness": "Ineffective"}]
    assert aggregate_risk_ce(controls) == "Ineffective"
    assert aggregate_risk_ce([{"overall_effectiveness": None}]) is None


def test_saved_scores_give_a_rating_only_when_complete():
    scores = {
        "likelihood_score": 3,
        "financial_impact": 2,
        "regulatory_impact": 1,
        "legal_impact": 1,
        "customer_impact": 4,
        "reputational_impact": 2,
    }
    assert rate(scores) == ("Likely", "Very High")
    assert rate({**scores, "legal_impact": None}) is None
