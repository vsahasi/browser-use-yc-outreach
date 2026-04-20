from pydantic import BaseModel


class YCCompany(BaseModel):
    name: str
    yc_url: str
    website_url: str | None
    description: str
    batch: str
    team_size: str | None
    founders: list[str]


class WebsiteSignals(BaseModel):
    product_description: str | None
    latest_blog_post: str | None
    latest_changelog: str | None


class LinkedInSignals(BaseModel):
    headcount: int | None
    headcount_growth: str | None
    recent_hires: list[str] | None
    founder_headline: str | None
    founder_recent_posts: list[str] | None


class TwitterSignals(BaseModel):
    handle: str | None
    recent_posts: list[str]


class CrunchbaseSignals(BaseModel):
    last_round: str | None
    last_round_amount: str | None
    last_round_date: str | None
    total_raised: str | None


class ResearchMetadata(BaseModel):
    sources_attempted: list[str]
    sources_succeeded: list[str]
    sources_failed: dict[str, str]
    total_tokens_used: int
    total_cost_usd: float
    duration_seconds: float


class CompanyProfile(BaseModel):
    company: YCCompany
    website: WebsiteSignals | None
    linkedin: LinkedInSignals | None
    twitter: TwitterSignals | None
    crunchbase: CrunchbaseSignals | None
    research_metadata: ResearchMetadata


class SynthesizedProfile(BaseModel):
    company_name: str
    funding_stage: str
    recent_shipped_product: str | None
    founder_personality_signal: str | None
    outreach_hook: str
    hook_strength: int


class OutreachEmail(BaseModel):
    company_name: str
    recipient: str
    subject: str
    body: str
    hook_used: str


class PipelineResult(BaseModel):
    company: YCCompany
    profile: CompanyProfile
    synthesis: SynthesizedProfile
    email: OutreachEmail
    cost_usd: float
    duration_seconds: float


class YCCompanyList(BaseModel):
    companies: list[YCCompany]
