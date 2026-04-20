import asyncio
import logging

import click

from config import PipelineConfig
from orchestrator import run_pipeline

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
)


@click.group()
def cli():
    """YC Founder Research + Outreach Agent powered by Browser Use."""
    pass


@cli.command()
@click.option("--batch", default=None, help="YC batch to research (e.g. W25, S24)")
@click.option("--company", default=None, help="Single company name to research")
@click.option("--max-companies", default=20, help="Max companies to process")
@click.option("--concurrency", default=3, help="Max parallel browser sessions")
@click.option("--headless/--no-headless", default=True, help="Run browsers in headless mode")
@click.option("--skip-linkedin", is_flag=True, help="Skip LinkedIn research")
@click.option("--skip-twitter", is_flag=True, help="Skip Twitter/X research")
@click.option("--skip-crunchbase", is_flag=True, help="Skip Crunchbase research")
@click.option("--output", default="./output", help="Output directory for dashboard")
def run(batch, company, max_companies, concurrency, headless, skip_linkedin, skip_twitter, skip_crunchbase, output):
    """Run the full research + outreach pipeline."""
    if not batch and not company:
        raise click.UsageError("Either --batch or --company must be provided")
    if batch and company:
        raise click.UsageError("--batch and --company are mutually exclusive")

    config = PipelineConfig.from_env_and_args(
        batch=batch,
        company=company,
        max_companies=max_companies,
        concurrency=concurrency,
        headless=headless,
        skip_linkedin=skip_linkedin,
        skip_twitter=skip_twitter,
        skip_crunchbase=skip_crunchbase,
        output_dir=output,
    )

    if not config.anthropic_api_key:
        raise click.UsageError("ANTHROPIC_API_KEY not set in .env")

    asyncio.run(run_pipeline(config))


if __name__ == "__main__":
    cli()
