import asyncio
import logging

from browser_use import Agent, BrowserSession, BrowserProfile
from browser_use.llm.anthropic.chat import ChatAnthropic

from models import LinkedInSignals, YCCompany

logger = logging.getLogger(__name__)


async def research_linkedin(
    company: YCCompany,
    semaphore: asyncio.Semaphore,
    headless: bool = True,
) -> LinkedInSignals:
    """Search LinkedIn for company info and founder profile."""
    founder_name = company.founders[0] if company.founders else company.name

    async with semaphore:
        llm = ChatAnthropic(model="claude-sonnet-4-6")
        session = BrowserSession(
            browser_profile=BrowserProfile(headless=headless)
        )

        agent = Agent(
            task=(
                f"1. Go to https://www.google.com and search for '{company.name} LinkedIn company page'.\n"
                f"   Find and navigate to their LinkedIn company page.\n"
                f"   Extract: employee headcount number, headcount growth percentage if visible.\n"
                f"   Look for recent hires in the 'People' section (get up to 3 names + titles).\n"
                f"\n"
                f"2. Then search Google for '{founder_name} {company.name} LinkedIn'.\n"
                f"   Find and navigate to the founder's LinkedIn profile.\n"
                f"   Extract: their headline, and their last 3 posts/activity items (text only).\n"
                f"\n"
                f"If LinkedIn blocks you or requires login, set fields to null and stop.\n"
            ),
            llm=llm,
            browser_session=session,
            output_model_schema=LinkedInSignals,
            max_failures=3,
            use_vision=True,
            step_timeout=120,
        )

        history = await asyncio.wait_for(agent.run(max_steps=10), timeout=120)
        await session.stop()

        raw = history.final_result()
        if raw is None:
            raise RuntimeError(f"LinkedIn agent returned no result for {company.name}")

        return LinkedInSignals.model_validate_json(raw)
