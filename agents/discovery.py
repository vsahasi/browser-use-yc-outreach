import logging

import httpx

from models import YCCompany

logger = logging.getLogger(__name__)

YC_API_URL = "https://api.ycombinator.com/v0.1/companies"


async def discover_companies(
    batch: str | None,
    max_companies: int,
    headless: bool = True,
    concurrency: int = 3,
    company_name: str | None = None,
) -> list[YCCompany]:
    """Fetch companies from the YC public API. No browser needed."""
    async with httpx.AsyncClient(timeout=30) as client:
        if company_name:
            logger.info(f"Searching YC API for '{company_name}'")
            resp = await client.get(YC_API_URL, params={"q": company_name, "page": 1})
        else:
            logger.info(f"Fetching W25 companies from YC API")
            resp = await client.get(YC_API_URL, params={"batch": batch, "page": 1})

        resp.raise_for_status()
        data = resp.json()

    companies = []
    for item in data.get("companies", [])[:max_companies]:
        companies.append(YCCompany(
            name=item["name"],
            yc_url=item["url"],
            website_url=item.get("website"),
            description=item.get("oneLiner", ""),
            batch=item.get("batch", batch or ""),
            team_size=str(item["teamSize"]) if item.get("teamSize") else None,
            founders=[],  # API doesn't return founders, synthesis can work without
        ))

    logger.info(f"Got {len(companies)} companies from YC API")
    return companies
