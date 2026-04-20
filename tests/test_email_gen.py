from email_gen import build_email_prompt
from models import SynthesizedProfile


def test_build_email_prompt():
    synth = SynthesizedProfile(
        company_name="Acme AI",
        funding_stage="Seed",
        recent_shipped_product="Launched v2 with RAG support",
        founder_personality_signal="technical and direct",
        outreach_hook="Saw your v2 launch with RAG — clever move",
        hook_strength=8,
    )
    prompt = build_email_prompt(
        synth,
        founder_name="Alice Smith",
        user_name="Veer Sahasi",
    )
    assert "Acme AI" in prompt
    assert "Alice Smith" in prompt
    assert "Veer Sahasi" in prompt
    assert "Launched v2 with RAG support" in prompt
    assert "Saw your v2 launch with RAG" in prompt
