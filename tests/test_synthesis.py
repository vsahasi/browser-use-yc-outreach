from synthesis import build_synthesis_prompt
from models import (
    YCCompany,
    CompanyProfile,
    WebsiteSignals,
    ResearchMetadata,
)


def test_build_synthesis_prompt_with_partial_signals():
    company = YCCompany(
        name="Acme AI",
        yc_url="https://www.ycombinator.com/companies/acme-ai",
        website_url="https://acme.ai",
        description="AI-powered widget platform",
        batch="W25",
        team_size="5",
        founders=["Alice Smith", "Bob Jones"],
    )
    meta = ResearchMetadata(
        sources_attempted=["website"],
        sources_succeeded=["website"],
        sources_failed={},
        total_tokens_used=0,
        total_cost_usd=0,
        duration_seconds=0,
    )
    profile = CompanyProfile(
        company=company,
        website=WebsiteSignals(
            product_description="AI widgets for enterprise",
            latest_blog_post="Launched v2 - now with RAG support",
            latest_changelog=None,
        ),
        linkedin=None,
        twitter=None,
        crunchbase=None,
        research_metadata=meta,
    )
    prompt = build_synthesis_prompt(profile)
    assert "Acme AI" in prompt
    assert "AI widgets for enterprise" in prompt
    assert "Launched v2" in prompt
    assert "No data available" in prompt  # for missing linkedin/twitter/crunchbase
