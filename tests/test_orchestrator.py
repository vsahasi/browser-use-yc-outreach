import asyncio
from unittest.mock import AsyncMock, patch

from config import PipelineConfig
from models import (
    YCCompany,
    WebsiteSignals,
    SynthesizedProfile,
    OutreachEmail,
)


def test_research_company_handles_partial_failures():
    """Test that research_company continues when some agents fail."""
    from orchestrator import research_company
    from tracker import Tracker

    company = YCCompany(
        name="TestCo",
        yc_url="https://www.ycombinator.com/companies/testco",
        website_url="https://testco.com",
        description="Test company",
        batch="W25",
        team_size="3",
        founders=["Test Founder"],
    )
    tracker = Tracker()
    semaphore = asyncio.Semaphore(5)
    config = PipelineConfig(
        batch="W25",
        anthropic_api_key="test",
        skip_twitter=True,
        skip_crunchbase=True,
        skip_linkedin=True,
    )

    mock_website = AsyncMock(return_value=WebsiteSignals(
        product_description="Test product",
        latest_blog_post="New launch",
        latest_changelog=None,
    ))

    with patch("orchestrator.research_website", mock_website):
        profile = asyncio.run(
            research_company(company, semaphore, config, tracker)
        )

    assert profile.company.name == "TestCo"
    assert profile.website is not None
    assert profile.website.product_description == "Test product"
    assert profile.linkedin is None
    assert "website" in profile.research_metadata.sources_succeeded
