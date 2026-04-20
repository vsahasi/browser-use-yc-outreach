# YC Founder Research + Outreach Agent

A Browser Use-powered multi-agent pipeline that autonomously researches YC companies and generates personalized cold emails.

**20 companies in ~8 minutes. $0.14/company vs ~$8 for a human VA.**

## What it does

Given a YC batch (e.g. "W25"), this agent:

1. **Discovers** companies from the YC directory
2. **Researches** each company in parallel across 4 sources:
   - Company website (product, blog, changelog)
   - LinkedIn (headcount, recent hires, founder posts)
   - X/Twitter (founder's last 3 posts)
   - Crunchbase (funding round, amount)
3. **Synthesizes** all signals into a structured profile with an outreach hook
4. **Generates** a personalized 4-sentence cold email per company
5. **Renders** a sortable HTML dashboard with all results

## Quick Start

```bash
# Install
pip install -r requirements.txt
uvx browser-use install

# Set your API key
cp .env.example .env
# Edit .env with your ANTHROPIC_API_KEY

# Run demo (5 companies, visible browser)
make demo

# Run full batch
python main.py run --batch W25 --max-companies 20
```

## Usage

```bash
# Research a specific YC batch
python main.py run --batch W25

# Research a single company
python main.py run --company "Stripe"

# Skip unreliable sources for faster runs
python main.py run --batch W25 --skip-linkedin --skip-crunchbase

# Show the browser (for recording demos)
python main.py run --batch W25 --max-companies 5 --no-headless

# Customize concurrency
python main.py run --batch W25 --concurrency 10
```

## Architecture

```
CLI (click)
  ├── Discovery Agent (Browser Use) → YC directory scraping
  ├── Research Agents (Browser Use, parallel) → website, LinkedIn, X, Crunchbase
  ├── Synthesis (Claude API) → structured profile + outreach hook
  ├── Email Gen (Claude API) → personalized cold email
  └── Dashboard → sortable HTML table
```

Key design decisions:
- **Separate BrowserSession per agent** — avoids tab interference in parallel execution
- **Graceful degradation** — if LinkedIn blocks you, you still get website + YC data
- **Cost tracking** — every agent step tracked, final cost breakdown in dashboard

## Cost Breakdown

| Step | Est. tokens | Est. cost |
|------|-------------|-----------|
| Discovery (per company) | ~500 | $0.003 |
| Website research | ~2,000 | $0.014 |
| LinkedIn research | ~3,000 | $0.020 |
| Twitter research | ~2,000 | $0.014 |
| Crunchbase research | ~2,000 | $0.014 |
| Synthesis | ~1,500 | $0.010 |
| Email generation | ~800 | $0.005 |
| **Total per company** | **~12,000** | **~$0.08-0.14** |

## Reliability

Run `make reliability` to test 10 runs on 5 companies. Results saved to `output/reliability/`.

Expected reliability by source:
- **YC directory**: ~99% (public, no auth)
- **Company websites**: ~95% (public, occasionally down)
- **LinkedIn**: ~40-60% (aggressive bot detection)
- **X/Twitter**: ~70-80% (bot detection, but less aggressive)
- **Crunchbase**: ~50-70% (paywall after a few pages)

## Tests

```bash
make test
```

## What Browser Use Should Add

_Issues filed separately — see linked GitHub issues._

1. **Parallel session auth state** — No first-class way to share auth/cookies across parallel BrowserSessions. Each agent starts fresh, meaning you can't log into LinkedIn once and reuse the session.

2. **Retry with strategy rotation** — When an agent hits a wall (CAPTCHA, rate limit), there's no built-in pattern for "try a different approach" (e.g., Google search instead of direct navigation).

3. **Human-in-the-loop escape hatch** — No mechanism to pause an agent and ask a human to solve a CAPTCHA or click through an auth flow, then resume.
