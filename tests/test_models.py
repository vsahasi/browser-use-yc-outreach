from models import (
    YCCompany,
    WebsiteSignals,
    LinkedInSignals,
    TwitterSignals,
    CrunchbaseSignals,
    ResearchMetadata,
    CompanyProfile,
    SynthesizedProfile,
    OutreachEmail,
    PipelineResult,
)


def test_yc_company_minimal():
    c = YCCompany(
        name="Acme AI",
        yc_url="https://www.ycombinator.com/companies/acme-ai",
        website_url=None,
        description="AI for widgets",
        batch="W25",
        team_size=None,
        founders=[],
    )
    assert c.name == "Acme AI"
    assert c.website_url is None


def test_company_profile_with_partial_signals():
    company = YCCompany(
        name="Acme AI",
        yc_url="https://www.ycombinator.com/companies/acme-ai",
        website_url="https://acme.ai",
        description="AI for widgets",
        batch="W25",
        team_size="5",
        founders=["Alice", "Bob"],
    )
    meta = ResearchMetadata(
        sources_attempted=["website", "linkedin"],
        sources_succeeded=["website"],
        sources_failed={"linkedin": "Rate limited"},
        total_tokens_used=1500,
        total_cost_usd=0.02,
        duration_seconds=12.5,
    )
    profile = CompanyProfile(
        company=company,
        website=WebsiteSignals(
            product_description="AI widgets",
            latest_blog_post="Launched v2",
            latest_changelog=None,
        ),
        linkedin=None,
        twitter=None,
        crunchbase=None,
        research_metadata=meta,
    )
    assert profile.linkedin is None
    assert profile.research_metadata.sources_failed["linkedin"] == "Rate limited"


def test_pipeline_result_full():
    company = YCCompany(
        name="Acme AI",
        yc_url="https://www.ycombinator.com/companies/acme-ai",
        website_url="https://acme.ai",
        description="AI for widgets",
        batch="W25",
        team_size="5",
        founders=["Alice"],
    )
    meta = ResearchMetadata(
        sources_attempted=["website"],
        sources_succeeded=["website"],
        sources_failed={},
        total_tokens_used=1000,
        total_cost_usd=0.01,
        duration_seconds=8.0,
    )
    profile = CompanyProfile(
        company=company,
        website=WebsiteSignals(
            product_description="AI widgets",
            latest_blog_post=None,
            latest_changelog=None,
        ),
        linkedin=None,
        twitter=None,
        crunchbase=None,
        research_metadata=meta,
    )
    synthesis = SynthesizedProfile(
        company_name="Acme AI",
        funding_stage="Seed",
        recent_shipped_product="v2 launch",
        founder_personality_signal="technical, direct",
        outreach_hook="Saw your v2 launch",
        hook_strength=7,
    )
    email = OutreachEmail(
        company_name="Acme AI",
        recipient="Alice",
        subject="Re: your v2 launch",
        body="Four sentence email here.",
        hook_used="Saw your v2 launch",
    )
    result = PipelineResult(
        company=company,
        profile=profile,
        synthesis=synthesis,
        email=email,
        cost_usd=0.01,
        duration_seconds=8.0,
    )
    assert result.synthesis.hook_strength == 7
    assert result.email.recipient == "Alice"
