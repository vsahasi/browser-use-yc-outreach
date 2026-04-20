import os
import tempfile

from dashboard import render_dashboard
from models import (
    YCCompany,
    CompanyProfile,
    WebsiteSignals,
    ResearchMetadata,
    SynthesizedProfile,
    OutreachEmail,
    PipelineResult,
)


def _make_result(name: str, hook_strength: int) -> PipelineResult:
    company = YCCompany(
        name=name,
        yc_url=f"https://www.ycombinator.com/companies/{name.lower().replace(' ', '-')}",
        website_url=f"https://{name.lower().replace(' ', '')}.com",
        description=f"{name} does things",
        batch="W25",
        team_size="5",
        founders=["Alice"],
    )
    meta = ResearchMetadata(
        sources_attempted=["website", "linkedin"],
        sources_succeeded=["website"],
        sources_failed={"linkedin": "Rate limited"},
        total_tokens_used=1500,
        total_cost_usd=0.02,
        duration_seconds=10.0,
    )
    profile = CompanyProfile(
        company=company,
        website=WebsiteSignals(
            product_description=f"{name} platform",
            latest_blog_post="New feature",
            latest_changelog=None,
        ),
        linkedin=None,
        twitter=None,
        crunchbase=None,
        research_metadata=meta,
    )
    synthesis = SynthesizedProfile(
        company_name=name,
        funding_stage="Seed",
        recent_shipped_product="v2",
        founder_personality_signal="technical",
        outreach_hook=f"Saw {name}'s v2 launch",
        hook_strength=hook_strength,
    )
    email = OutreachEmail(
        company_name=name,
        recipient="Alice",
        subject=f"Re: {name} v2",
        body="Four sentence email.",
        hook_used=f"Saw {name}'s v2 launch",
    )
    return PipelineResult(
        company=company,
        profile=profile,
        synthesis=synthesis,
        email=email,
        cost_usd=0.02,
        duration_seconds=10.0,
    )


def test_render_dashboard_creates_html():
    results = [_make_result("Acme", 8), _make_result("Beta", 5)]
    tracker_summary = {
        "total_tokens": 3000,
        "total_cost": 0.04,
        "sources": {
            "website": {"attempted": 2, "succeeded": 2, "success_rate": 1.0, "failures": []},
            "linkedin": {"attempted": 2, "succeeded": 0, "success_rate": 0.0, "failures": [("Acme", "Rate limited"), ("Beta", "Rate limited")]},
        },
        "company_costs": {"Acme": 0.02, "Beta": 0.02},
    }

    with tempfile.TemporaryDirectory() as tmpdir:
        path = render_dashboard(results, tracker_summary, tmpdir)
        assert os.path.exists(path)
        html = open(path).read()
        assert "Acme" in html
        assert "Beta" in html
        assert "$0.04" in html
        assert "sort" in html.lower()
