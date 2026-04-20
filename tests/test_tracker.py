from tracker import Tracker


def test_record_agent_success():
    t = Tracker()
    t.record_agent(
        company="Acme",
        source="website",
        success=True,
        tokens_used=1500,
        cost_usd=0.02,
        duration=5.0,
    )
    assert t.total_tokens == 1500
    assert t.total_cost == 0.02
    assert t.source_stats["website"]["attempted"] == 1
    assert t.source_stats["website"]["succeeded"] == 1


def test_record_agent_failure():
    t = Tracker()
    t.record_agent(
        company="Acme",
        source="linkedin",
        success=False,
        tokens_used=500,
        cost_usd=0.005,
        duration=3.0,
        error="Rate limited",
    )
    assert t.source_stats["linkedin"]["attempted"] == 1
    assert t.source_stats["linkedin"]["succeeded"] == 0
    assert t.source_stats["linkedin"]["failures"][0] == ("Acme", "Rate limited")


def test_company_cost():
    t = Tracker()
    t.record_agent("Acme", "website", True, 1000, 0.01, 5.0)
    t.record_agent("Acme", "linkedin", True, 500, 0.005, 3.0)
    t.record_agent("Beta", "website", True, 1000, 0.01, 4.0)
    assert t.company_cost("Acme") == 0.015
    assert t.company_cost("Beta") == 0.01


def test_summary():
    t = Tracker()
    t.record_agent("Acme", "website", True, 1000, 0.01, 5.0)
    t.record_agent("Acme", "linkedin", False, 500, 0.005, 3.0, "Blocked")
    s = t.summary()
    assert s["total_tokens"] == 1500
    assert s["total_cost"] == 0.015
    assert s["sources"]["website"]["success_rate"] == 1.0
    assert s["sources"]["linkedin"]["success_rate"] == 0.0
