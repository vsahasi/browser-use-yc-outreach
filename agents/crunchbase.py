import asyncio
import logging
import re

from browser_use import Agent, BrowserSession, BrowserProfile
from browser_use.llm.anthropic.chat import ChatAnthropic

from models import CrunchbaseSignals, YCCompany

logger = logging.getLogger(__name__)


def _slugify(name: str) -> str:
    """Convert company name to Crunchbase URL slug."""
    slug = name.lower().strip()
    slug = re.sub(r"[^a-z0-9\s-]", "", slug)
    slug = re.sub(r"[\s]+", "-", slug)
    return slug


async def research_crunchbase(
    company: YCCompany,
    semaphore: asyncio.Semaphore,
    headless: bool = True,
) -> CrunchbaseSignals:
    """Navigate to Crunchbase and extract funding information."""
    slug = _slugify(company.name)

    async with semaphore:
        llm = ChatAnthropic(model="claude-sonnet-4-6")
        session = BrowserSession(
            browser_profile=BrowserProfile(headless=headless)
        )

        agent = Agent(
            task=(
                f"1. Navigate to https://www.crunchbase.com/organization/{slug}\n"
                f"   If the page doesn't exist, try searching on https://www.crunchbase.com/discover/organization.companies for '{company.name}'.\n"
                f"2. Extract funding information:\n"
                f"   - last_round: the most recent funding round type (e.g. 'Seed', 'Series A')\n"
                f"   - last_round_amount: the amount raised in the last round (e.g. '$5M')\n"
                f"   - last_round_date: when the last round was (e.g. 'Jan 2025')\n"
                f"   - total_raised: total funding raised\n"
                f"\n"
                f"If Crunchbase shows a paywall or blocks access, set all fields to null.\n"
            ),
            llm=llm,
            browser_session=session,
            output_model_schema=CrunchbaseSignals,
            max_failures=3,
            use_vision=True,
            step_timeout=120,
        )

        history = await asyncio.wait_for(agent.run(max_steps=10), timeout=120)
        await session.stop()

        raw = history.final_result()
        if raw is None:
            raise RuntimeError(f"Crunchbase agent returned no result for {company.name}")

        return CrunchbaseSignals.model_validate_json(raw)
