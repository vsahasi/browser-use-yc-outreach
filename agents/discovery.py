import asyncio
import logging

from browser_use import Agent, BrowserSession, BrowserProfile
from langchain_anthropic import ChatAnthropic
from pydantic import BaseModel

from models import YCCompany, YCCompanyList

logger = logging.getLogger(__name__)


class YCDirectoryEntry(BaseModel):
    """Minimal company info from YC directory listing page."""
    name: str
    yc_url: str
    description: str
    batch: str


class YCDirectoryResult(BaseModel):
    companies: list[YCDirectoryEntry]


class YCDetailResult(BaseModel):
    """Full company info from individual YC company page."""
    name: str
    yc_url: str
    website_url: str | None
    description: str
    batch: str
    team_size: str | None
    founders: list[str]


async def discover_companies(
    batch: str | None,
    max_companies: int,
    headless: bool = True,
    concurrency: int = 5,
    company_name: str | None = None,
) -> list[YCCompany]:
    """Two-phase discovery: list page -> parallel detail pages.

    If company_name is provided instead of batch, searches YC for that specific company.
    """
    if company_name:
        logger.info(f"Single company mode: searching for '{company_name}'")
        entries = await _search_single_company(company_name, headless)
    else:
        logger.info(f"Phase 1: Scraping YC directory for batch {batch}")
        entries = await _scrape_directory(batch, max_companies, headless)

    logger.info(f"Found {len(entries)} companies in directory")

    # Phase 2: Scrape detail pages in parallel
    logger.info(f"Phase 2: Scraping {len(entries)} detail pages")
    semaphore = asyncio.Semaphore(concurrency)
    tasks = [_scrape_detail(entry, headless, semaphore) for entry in entries]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    companies = []
    for i, result in enumerate(results):
        if isinstance(result, Exception):
            logger.error(f"Failed to scrape detail for {entries[i].name}: {result}")
            # Fall back to directory-level data
            companies.append(YCCompany(
                name=entries[i].name,
                yc_url=entries[i].yc_url,
                website_url=None,
                description=entries[i].description,
                batch=entries[i].batch,
                team_size=None,
                founders=[],
            ))
        else:
            companies.append(result)

    return companies


async def _search_single_company(
    company_name: str, headless: bool
) -> list[YCDirectoryEntry]:
    """Search YC for a specific company by name."""
    llm = ChatAnthropic(model="claude-sonnet-4-6")
    session = BrowserSession(
        browser_profile=BrowserProfile(headless=headless)
    )

    agent = Agent(
        task=(
            f"Navigate to https://www.ycombinator.com/companies?q={company_name}\n"
            f"Find the company '{company_name}' in the results.\n"
            f"Extract:\n"
            f"- name: the company name\n"
            f"- yc_url: the full URL to their YC company page\n"
            f"- description: their one-line description\n"
            f"- batch: their YC batch\n"
        ),
        llm=llm,
        browser_session=session,
        output_model_schema=YCDirectoryResult,
        max_failures=3,
        use_vision=True,
    )

    history = await agent.run(max_steps=10)
    await session.stop()

    raw = history.final_result()
    if raw is None:
        raise RuntimeError(f"Could not find company '{company_name}' on YC")

    parsed = YCDirectoryResult.model_validate_json(raw)
    return parsed.companies[:1]


async def _scrape_directory(
    batch: str, max_companies: int, headless: bool
) -> list[YCDirectoryEntry]:
    """Phase 1: Scrape the YC directory listing page."""
    llm = ChatAnthropic(model="claude-sonnet-4-6")
    session = BrowserSession(
        browser_profile=BrowserProfile(headless=headless)
    )

    agent = Agent(
        task=(
            f"Navigate to https://www.ycombinator.com/companies?batch={batch}\n"
            f"Wait for the page to fully load. Scroll down to load more companies if needed.\n"
            f"Extract the first {max_companies} companies visible. For each company get:\n"
            f"- name: the company name\n"
            f"- yc_url: the full URL to their YC company page (starts with https://www.ycombinator.com/companies/)\n"
            f"- description: their one-line description\n"
            f"- batch: '{batch}'\n"
        ),
        llm=llm,
        browser_session=session,
        output_model_schema=YCDirectoryResult,
        max_failures=3,
        use_vision=True,
    )

    history = await agent.run(max_steps=15)
    await session.stop()

    raw = history.final_result()
    if raw is None:
        raise RuntimeError(f"Discovery agent returned no results for batch {batch}")

    parsed = YCDirectoryResult.model_validate_json(raw)
    return parsed.companies[:max_companies]


async def _scrape_detail(
    entry: YCDirectoryEntry, headless: bool, semaphore: asyncio.Semaphore
) -> YCCompany:
    """Phase 2: Scrape a single YC company detail page."""
    async with semaphore:
        llm = ChatAnthropic(model="claude-sonnet-4-6")
        session = BrowserSession(
            browser_profile=BrowserProfile(headless=headless)
        )

        agent = Agent(
            task=(
                f"Navigate to {entry.yc_url}\n"
                f"Extract the following information:\n"
                f"- name: '{entry.name}'\n"
                f"- yc_url: '{entry.yc_url}'\n"
                f"- website_url: the company's website URL (look for an external link, not the YC page)\n"
                f"- description: their full description\n"
                f"- batch: '{entry.batch}'\n"
                f"- team_size: number of employees if shown\n"
                f"- founders: list of founder names shown on the page\n"
            ),
            llm=llm,
            browser_session=session,
            output_model_schema=YCDetailResult,
            max_failures=3,
            use_vision=True,
        )

        history = await agent.run(max_steps=10)
        await session.stop()

        raw = history.final_result()
        if raw is None:
            raise RuntimeError(f"Detail agent returned no result for {entry.name}")

        detail = YCDetailResult.model_validate_json(raw)
        return YCCompany(
            name=detail.name,
            yc_url=detail.yc_url,
            website_url=detail.website_url,
            description=detail.description,
            batch=detail.batch,
            team_size=detail.team_size,
            founders=detail.founders,
        )
