import asyncio
import logging

from browser_use import Agent, BrowserSession, BrowserProfile
from browser_use.llm.anthropic.chat import ChatAnthropic

from models import TwitterSignals, YCCompany

logger = logging.getLogger(__name__)


async def research_twitter(
    company: YCCompany,
    semaphore: asyncio.Semaphore,
    headless: bool = True,
) -> TwitterSignals:
    """Search X/Twitter for founder's profile and recent posts."""
    founder_name = company.founders[0] if company.founders else company.name

    async with semaphore:
        llm = ChatAnthropic(model="claude-sonnet-4-6")
        session = BrowserSession(
            browser_profile=BrowserProfile(headless=headless)
        )

        agent = Agent(
            task=(
                f"1. Go to https://www.google.com and search for '{founder_name} {company.name} site:x.com OR site:twitter.com'.\n"
                f"2. Find and navigate to the founder's X/Twitter profile.\n"
                f"3. Extract their handle (e.g. @username).\n"
                f"4. Get the text of their last 3 posts/tweets (just the text, no retweets).\n"
                f"\n"
                f"If you can't find their profile or X blocks you, set handle to null and recent_posts to empty list.\n"
            ),
            llm=llm,
            browser_session=session,
            output_model_schema=TwitterSignals,
            max_failures=3,
            use_vision=True,
            step_timeout=120,
        )

        history = await asyncio.wait_for(agent.run(max_steps=10), timeout=120)
        await session.stop()

        raw = history.final_result()
        if raw is None:
            raise RuntimeError(f"Twitter agent returned no result for {company.name}")

        return TwitterSignals.model_validate_json(raw)
