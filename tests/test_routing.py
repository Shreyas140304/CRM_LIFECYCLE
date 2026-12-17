
from src.lead_scoring import classify_lead

def test_disqualified_lead():
    row = {
        "lead_status": "Disqualified",
        "lead_score": 20,
        "company_size": 100
    }

    stage, team, priority, reason = classify_lead(
        row, {}, set(), set()
    )

    assert stage == "Disqualified"
    assert team == "Reactivation"


def test_sql_lead():
    row = {
        "lead_status": "Qualified",
        "lead_score": 20,
        "company_size": 100
    }

    stage, team, priority, reason = classify_lead(
        row, {}, set(), set()
    )

    assert stage == "SQL"
    assert team == "Inside Sales"


def test_enterprise_opportunity():
    row = {
        "lead_id": "L001",
        "lead_status": "Working",
        "lead_score": 5,
        "company_size": 1000
    }

    indicators = {"open_opportunity": {"L001"}}

    stage, team, priority, reason = classify_lead(
        row, indicators, set(), set()
    )

    assert stage == "Opportunity"
    assert team == "Enterprise Sales"
