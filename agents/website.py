import asyncio
import logging

from browser_use import Agent, BrowserSession, BrowserProfile
from browser_use.llm.anthropic.chat import ChatAnthropic

from models import WebsiteSignals, YCCompany

logger = logging.getLogger(__name__)


async def research_website(
    company: YCCompany,
    semaphore: asyncio.Semaphore,
    headless: bool = True,
) -> WebsiteSignals:
    """Navigate to company website and extract product/blog signals."""
    if not company.website_url:
        raise ValueError(f"No website URL for {company.name}")

    async with semaphore:
        llm = ChatAnthropic(model="claude-sonnet-4-6")
        session = BrowserSession(
            browser_profile=BrowserProfile(headless=headless)
        )

        agent = Agent(
            task=(
                f"Navigate to {company.website_url}\n"
                f"1. Read the homepage and extract a 1-2 sentence product description.\n"
                f"2. Look for a blog, changelog, or news section (try /blog, /changelog, /news, /updates).\n"
                f"3. If found, get the title and a 1-sentence summary of the latest post.\n"
                f"4. If there's a changelog, get the latest entry title.\n"
                f"If any section doesn't exist, set its field to null.\n"
            ),
            llm=llm,
            browser_session=session,
            output_model_schema=WebsiteSignals,
            max_failures=3,
            use_vision=True,
            step_timeout=120,
        )

        history = await asyncio.wait_for(agent.run(max_steps=10), timeout=120)
        await session.stop()

        raw = history.final_result()
        if raw is None:
            raise RuntimeError(f"Website agent returned no result for {company.name}")

        return WebsiteSignals.model_validate_json(raw)
