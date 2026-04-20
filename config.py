import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass
class PipelineConfig:
    batch: str | None = None
    company: str | None = None
    max_companies: int = 20
    concurrency: int = 3
    headless: bool = True
    skip_linkedin: bool = False
    skip_twitter: bool = False
    skip_crunchbase: bool = False
    output_dir: str = "./output"
    anthropic_api_key: str = ""

    @classmethod
    def from_env_and_args(cls, **cli_args) -> "PipelineConfig":
        load_dotenv()
        api_key = os.getenv("ANTHROPIC_API_KEY", "")
        return cls(anthropic_api_key=api_key, **cli_args)
