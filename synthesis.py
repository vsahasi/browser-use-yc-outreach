import json
import logging
import re
from pathlib import Path

import anthropic

from models import CompanyProfile, SynthesizedProfile

logger = logging.getLogger(__name__)

PROMPT_PATH = Path(__file__).parent / "prompts" / "synthesis.txt"


def _format_signals(obj) -> str:
    """Format a Pydantic model or None into readable text."""
    if obj is None:
        return "No data available"
    return json.dumps(obj.model_dump(), indent=2)


def build_synthesis_prompt(profile: CompanyProfile) -> str:
    """Build the synthesis prompt from a company profile."""
    template = PROMPT_PATH.read_text()
    return template.format(
        company_name=profile.company.name,
        description=profile.company.description,
        batch=profile.company.batch,
        founders=", ".join(profile.company.founders) if profile.company.founders else "Unknown",
        website_signals=_format_signals(profile.website),
        linkedin_signals=_format_signals(profile.linkedin),
        twitter_signals=_format_signals(profile.twitter),
        crunchbase_signals=_format_signals(profile.crunchbase),
    )


async def synthesize(
    profile: CompanyProfile,
    api_key: str,
) -> SynthesizedProfile:
    """Call Claude API to synthesize research signals into a structured profile."""
    client = anthropic.AsyncAnthropic(api_key=api_key)
    prompt = build_synthesis_prompt(profile)

    response = await client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}],
    )

    text = response.content[0].text
    # Strip markdown code fences if present
    text = re.sub(r'^```(?:json)?\s*\n?', '', text.strip())
    text = re.sub(r'\n?```\s*$', '', text.strip())
    return SynthesizedProfile.model_validate_json(text)


async def synthesize_all(
    profiles: list[CompanyProfile],
    api_key: str,
) -> list[tuple[CompanyProfile, SynthesizedProfile]]:
    """Synthesize all profiles, skipping failures."""
    results = []
    for profile in profiles:
        try:
            synth = await synthesize(profile, api_key)
            results.append((profile, synth))
            logger.info(f"Synthesized {profile.company.name}: hook_strength={synth.hook_strength}")
        except Exception as e:
            logger.error(f"Synthesis failed for {profile.company.name}: {e}")
    return results
