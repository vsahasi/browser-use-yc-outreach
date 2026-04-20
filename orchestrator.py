import asyncio
import logging
import time

from models import (
    CompanyProfile,
    ResearchMetadata,
    PipelineResult,
)
from agents.discovery import discover_companies
from agents.website import research_website
from agents.linkedin import research_linkedin
from agents.twitter import research_twitter
from agents.crunchbase import research_crunchbase
from synthesis import synthesize_all
from email_gen import generate_emails
from dashboard import render_dashboard
from tracker import Tracker
from config import PipelineConfig

logger = logging.getLogger(__name__)


async def research_company(company, semaphore, config, tracker):
    """Run all research agents for a single company in parallel."""
    start = time.time()
    tasks = {}

    if company.website_url:
        tasks["website"] = research_website(company, semaphore, config.headless)
    if not config.skip_linkedin:
        tasks["linkedin"] = research_linkedin(company, semaphore, config.headless)
    if not config.skip_twitter:
        tasks["twitter"] = research_twitter(company, semaphore, config.headless)
    if not config.skip_crunchbase:
        tasks["crunchbase"] = research_crunchbase(company, semaphore, config.headless)

    sources_attempted = list(tasks.keys())
    results = await asyncio.gather(*tasks.values(), return_exceptions=True)

    # Map results back to source names
    source_results = dict(zip(tasks.keys(), results))

    website = None
    linkedin = None
    twitter = None
    crunchbase = None
    sources_succeeded = []
    sources_failed = {}

    for source, result in source_results.items():
        if isinstance(result, Exception):
            sources_failed[source] = str(result)
            tracker.record_agent(company.name, source, False, 0, 0, 0, str(result))
            logger.warning(f"{company.name}/{source}: FAILED - {result}")
        else:
            sources_succeeded.append(source)
            est_tokens = 2000
            est_cost = est_tokens * 0.000003 + 500 * 0.000015
            tracker.record_agent(company.name, source, True, est_tokens, est_cost, 0)
            logger.info(f"{company.name}/{source}: OK")

            if source == "website":
                website = result
            elif source == "linkedin":
                linkedin = result
            elif source == "twitter":
                twitter = result
            elif source == "crunchbase":
                crunchbase = result

    duration = time.time() - start
    meta = ResearchMetadata(
        sources_attempted=sources_attempted,
        sources_succeeded=sources_succeeded,
        sources_failed=sources_failed,
        total_tokens_used=0,
        total_cost_usd=tracker.company_cost(company.name),
        duration_seconds=duration,
    )

    return CompanyProfile(
        company=company,
        website=website,
        linkedin=linkedin,
        twitter=twitter,
        crunchbase=crunchbase,
        research_metadata=meta,
    )


async def run_pipeline(config: PipelineConfig) -> list[PipelineResult]:
    """Run the full outreach pipeline."""
    tracker = Tracker()
    pipeline_start = time.time()

    # Phase 1: Discovery
    logger.info(f"=== Phase 1: Discovery (batch={config.batch}, company={config.company}) ===")

    if config.batch:
        companies = await discover_companies(
            config.batch, config.max_companies, config.headless, config.concurrency
        )
    elif config.company:
        companies = await discover_companies(
            batch=None,
            max_companies=1,
            headless=config.headless,
            concurrency=1,
            company_name=config.company,
        )
    else:
        raise ValueError("Either --batch or --company must be provided")

    logger.info(f"Discovered {len(companies)} companies")

    # Phase 2: Research (parallel)
    logger.info(f"=== Phase 2: Research ({len(companies)} companies) ===")
    semaphore = asyncio.Semaphore(config.concurrency)
    profiles = await asyncio.gather(*[
        research_company(company, semaphore, config, tracker)
        for company in companies
    ])

    # Phase 3: Synthesis
    logger.info("=== Phase 3: Synthesis ===")
    synth_results = await synthesize_all(profiles, config.anthropic_api_key)

    for profile, synth in synth_results:
        tracker.record_agent(
            profile.company.name, "synthesis", True, 1500, 0.01, 0
        )

    # Phase 4: Email generation
    logger.info("=== Phase 4: Email Generation ===")
    email_results = await generate_emails(
        synth_results,
        user_name="Veer Sahasi",
        api_key=config.anthropic_api_key,
    )

    for profile, synth, email in email_results:
        tracker.record_agent(
            profile.company.name, "email_gen", True, 800, 0.005, 0
        )

    # Build final results
    pipeline_results = []
    for profile, synth, email in email_results:
        pipeline_results.append(PipelineResult(
            company=profile.company,
            profile=profile,
            synthesis=synth,
            email=email,
            cost_usd=tracker.company_cost(profile.company.name),
            duration_seconds=tracker.company_duration(profile.company.name),
        ))

    # Phase 5: Dashboard
    logger.info("=== Phase 5: Dashboard ===")
    dashboard_path = render_dashboard(
        pipeline_results, tracker.summary(), config.output_dir
    )

    # Summary
    pipeline_duration = time.time() - pipeline_start
    summary = tracker.summary()
    print(f"\n{'='*60}")
    print(f"Pipeline complete in {pipeline_duration:.1f}s")
    print(f"Companies: {len(pipeline_results)}")
    print(f"Total cost: ${summary['total_cost']:.3f}")
    if pipeline_results:
        print(f"Avg cost/company: ${summary['total_cost']/len(pipeline_results):.3f}")
    print(f"Dashboard: {dashboard_path}")
    print(f"\nSource reliability:")
    for source, stats in summary["sources"].items():
        print(f"  {source}: {stats['succeeded']}/{stats['attempted']} ({stats['success_rate']*100:.0f}%)")
    print(f"{'='*60}\n")

    return pipeline_results
