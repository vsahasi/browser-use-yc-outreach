import logging
import re
from pathlib import Path

import anthropic

from models import SynthesizedProfile, OutreachEmail

logger = logging.getLogger(__name__)

PROMPT_PATH = Path(__file__).parent / "prompts" / "email.txt"


def build_email_prompt(
    synth: SynthesizedProfile,
    founder_name: str,
    user_name: str,
) -> str:
    """Build the email generation prompt."""
    template = PROMPT_PATH.read_text()
    return template.format(
        user_name=user_name,
        founder_name=founder_name,
        company_name=synth.company_name,
        recent_shipped_product=synth.recent_shipped_product or "building in stealth",
        founder_personality_signal=synth.founder_personality_signal or "unknown",
        outreach_hook=synth.outreach_hook,
    )


async def generate_email(
    synth: SynthesizedProfile,
    founder_name: str,
    user_name: str,
    api_key: str,
) -> OutreachEmail:
    """Call Claude API to generate a personalized cold email."""
    client = anthropic.AsyncAnthropic(api_key=api_key)
    prompt = build_email_prompt(synth, founder_name, user_name)

    response = await client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=512,
        messages=[{"role": "user", "content": prompt}],
    )

    text = response.content[0].text
    # Strip markdown code fences if present
    text = re.sub(r'^```(?:json)?\s*\n?', '', text.strip())
    text = re.sub(r'\n?```\s*$', '', text.strip())
    return OutreachEmail.model_validate_json(text)


async def generate_emails(
    synth_results: list[tuple],
    user_name: str,
    api_key: str,
) -> list[tuple]:
    """Generate emails for all synthesized profiles.

    Args:
        synth_results: list of (CompanyProfile, SynthesizedProfile) tuples
        user_name: the sender's name
        api_key: Anthropic API key

    Returns:
        list of (CompanyProfile, SynthesizedProfile, OutreachEmail) tuples
    """
    results = []
    for profile, synth in synth_results:
        founder = profile.company.founders[0] if profile.company.founders else "Founder"
        try:
            email = await generate_email(synth, founder, user_name, api_key)
            results.append((profile, synth, email))
            logger.info(f"Generated email for {synth.company_name}: subject='{email.subject}'")
        except Exception as e:
            logger.error(f"Email gen failed for {synth.company_name}: {e}")
    return results
