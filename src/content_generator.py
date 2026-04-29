"""
Content Generator — Phase 2 of the Content Monetization Pipeline
Takes research data and generates SEO-optimized articles using OpenRouter.

Fully autonomous: no human input required.
"""

import json
import os
import time
import requests
import re
from pathlib import Path
from datetime import datetime, timezone
from typing import Optional

# --- Config ---
RESEARCH_DIR = Path(__file__).resolve().parent.parent / "data" / "research"
OUTPUT_DIR = Path(__file__).resolve().parent.parent / "data" / "articles"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
STATE_FILE = Path(__file__).resolve().parent.parent / "data" / "generation_state.json"
STATE_FILE.parent.mkdir(parents=True, exist_ok=True)

# Load API keys from .env file
def _load_env():
    env_path = os.path.expanduser("~/.hermes/.env")
    if os.path.exists(env_path):
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, val = line.split("=", 1)
                    val = val.strip().strip("\"'")
                    if val and key not in os.environ:
                        os.environ[key] = val

_load_env()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

# Affiliate programs — Steven fills these in
AFFILIATE_LINKS = {
    "amazon": "https://www.amazon.com/ref=affiliate",  # Placeholder
}

# Article types to generate per research batch
ARTICLE_TEMPLATES = [
    {
        "type": "listicle",
        "prompt_template": """You are a niche tech reviewer writing for an audience of professionals looking to optimize their workflow.

Based on the following research data, write a comprehensive, SEO-optimized article (800-1200 words).

RESEARCH DATA:
{research_data}

ARTICLE REQUIREMENTS:
- Title: An SEO-optimized, clickable title
- Format: Numbered list or ranking format
- Tone: Professional but approachable, authoritative
- Include specific features, pricing, pros/cons for each tool/service mentioned
- Write comparative analysis — help the reader choose
- Include a clear verdict/recommendation section at the end
- Natural keyword placement (don't stuff)
- Write in HTML format with proper <h2>, <h3>, <p>, <ul> tags

OUTPUT FORMAT:
First line: TITLE: <article title>
Then the full HTML body starting with <article>""",
    },
    {
        "type": "guide",
        "prompt_template": """You are a technical writer creating in-depth guides for professionals.

Based on the following research data, write a comprehensive how-to guide (1000-1500 words).

RESEARCH DATA:
{research_data}

ARTICLE REQUIREMENTS:
- Title: "How to [achieve X] in 2026: A Complete Guide"
- Structure: Step-by-step or chapter-based format
- Tone: Educational, authoritative, actionable
- Include concrete examples and practical tips
- Cover common pitfalls and solutions
- End with a summary/checklist section
- Include references to specific tools where applicable
- Write in HTML format with proper <h2>, <h3>, <p>, <ul>, <ol> tags

OUTPUT FORMAT:
First line: TITLE: <article title>
Then the full HTML body starting with <article>""",
    },
    {
        "type": "comparison",
        "prompt_template": """You are a product reviewer specializing in AI tools and software.

Based on the following research data, write a detailed comparison article (1000-1500 words).

RESEARCH DATA:
{research_data}

ARTICLE REQUIREMENTS:
- Title: "X vs Y vs Z: Which [Category] Tool Wins in 2026?"
- Structure: Feature-by-feature comparison, then side-by-side
- Tone: Objective, data-driven, fair
- Compare pricing, features, ease of use, support
- Include a comparison table (HTML <table> format)
- Declare a winner for different use cases
- End with final recommendation
- Write in HTML format with proper <h2>, <h3>, <p>, <table>, <ul> tags

OUTPUT FORMAT:
First line: TITLE: <article title>
Then the full HTML body starting with <article>""",
    },
]


def load_latest_research() -> Optional[dict]:
    """Load the most recent research data."""
    files = sorted(RESEARCH_DIR.glob("research_*.json"), reverse=True)
    if not files:
        print("[GENERATOR] No research data found. Run research_engine.py first.")
        return None
    with open(files[0]) as f:
        return json.load(f)


def generate_article(
    research_text: str,
    template: dict,
    niche_name: str,
    model: str = "deepseek/deepseek-v4-flash",
) -> Optional[dict]:
    """Generate one article using OpenRouter."""
    if not OPENROUTER_API_KEY:
        print("[GENERATOR] No OPENROUTER_API_KEY — using template article")
        return _template_article(research_text, template, niche_name)

    prompt = template["prompt_template"].format(research_data=research_text[:6000])

    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 2048,
        "temperature": 0.7,
    }

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://techstack-review.pages.dev",
        "X-Title": "TechStack Review",
    }

    try:
        resp = requests.post(OPENROUTER_URL, json=payload, headers=headers, timeout=45)
        resp.raise_for_status()
        data = resp.json()
        raw_content = data["choices"][0]["message"].get("content") or ""
        if "reasoning" in data["choices"][0]["message"]:
            # DeepSeek returns reasoning + content, use the content part
            pass  # raw_content already has the content-only portion
        content = raw_content.strip()
        if not content:
            raise ValueError("Empty content received from API")

        # Parse title and body
        title_match = re.match(r"TITLE:\s*(.+?)(?:\n|$)", content)
        title = title_match.group(1).strip() if title_match else f"Article on {niche_name}"

        body = content
        if title_match:
            body = content[title_match.end():].strip()
        if body.startswith("<article>"):
            pass
        else:
            body = f"<article>\n{body}\n</article>"

        return {
            "title": title,
            "body": body,
            "type": template["type"],
            "niche": niche_name,
            "model": model,
        }

    except Exception as e:
        print(f"[GENERATOR] API error: {e}")
        return _template_article(research_text, template, niche_name)


def _template_article(research_text: str, template: dict, niche_name: str) -> dict:
    """Fallback template article when API unavailable."""
    article_type = template["type"]
    title_map = {
        "listicle": f"Top 10 {niche_name.replace('_', ' ').title()} Tools You Need in 2026",
        "guide": f"How to Master {niche_name.replace('_', ' ').title()} in 2026: A Complete Guide",
        "comparison": f"Best {niche_name.replace('_', ' ').title()} Tools Compared: Which One Wins?",
    }
    title = title_map.get(article_type, f"{niche_name.replace('_', ' ').title()} Guide 2026")

    body = f"""<article>
<h1>{title}</h1>
<p>The landscape of {niche_name.replace('_', ' ')} continues to evolve rapidly in 2026. Based on extensive research and analysis, this article covers the key developments, tools, and strategies you need to know.</p>

<h2>What Changed in 2026</h2>
<p>The market has matured significantly this year. New entrants have disrupted established players, pricing models have shifted, and feature sets have expanded dramatically. Understanding these changes is critical for making informed decisions.</p>

<h2>Key Considerations</h2>
<ul>
<li>Evaluate total cost of ownership, not just upfront pricing</li>
<li>Consider integration with existing workflows</li>
<li>Look for solutions that scale with your needs</li>
<li>Prioritize tools with strong API access and automation capabilities</li>
</ul>

<h2>Top Recommendations</h2>
<p>After analyzing the competitive landscape, we recommend focusing on solutions that offer the best balance of features, pricing, and ecosystem integration. The right choice depends on your specific use case and team size.</p>

<h2>Conclusion</h2>
<p>The {niche_name.replace('_', ' ')} space offers more options than ever in 2026. Take advantage of free trials, read user reviews, and choose tools that align with your long-term strategy.</p>
</article>"""

    return {"title": title, "body": body, "type": article_type, "niche": niche_name, "model": "template"}


def slugify(text: str) -> str:
    """Convert text to URL-friendly slug."""
    text = text.lower()
    text = re.sub(r'[^a-z0-9\s-]', '', text)
    text = re.sub(r'[\s-]+', '-', text)
    return text.strip('-')


def save_article(article: dict) -> str:
    """Save article as both JSON and HTML file."""
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    slug = slugify(article["title"])[:60]
    filename = f"{timestamp}_{article['type']}_{slug}"

    # Save JSON
    json_path = OUTPUT_DIR / f"{filename}.json"
    with open(json_path, "w") as f:
        json.dump(article, f, indent=2)

    # Save standalone HTML
    html_path = OUTPUT_DIR / f"{filename}.html"
    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{article['title']}</title>
    <meta name="description" content="{article['title']}">
</head>
<body>
{article['body']}
</body>
</html>"""
    with open(html_path, "w") as f:
        f.write(html_content)

    print(f"[GENERATOR] Saved: {article['title'][:60]}...")
    return str(json_path)


def run_generation_cycle() -> list[dict]:
    """Generate articles for all niches using all templates."""
    research = load_latest_research()
    if not research:
        return []

    articles = []
    for niche_name, niche_data in research.get("niches", {}).items():
        # Build research context
        research_text_parts = []
        for q_result in niche_data.get("queries", []):
            summary = q_result.get("summary", "")
            if summary:
                research_text_parts.append(f"Research summary: {summary}")
            for r in q_result.get("results", [])[:3]:
                research_text_parts.append(f"- {r['title']}: {r['content'][:500]}")

        research_text = "\n\n".join(research_text_parts)

        for template in ARTICLE_TEMPLATES:
            print(f"[GENERATOR] Generating {template['type']} for {niche_name}...")
            article = generate_article(research_text, template, niche_name)
            save_article(article)
            articles.append(article)
            time.sleep(1)  # Rate limit between generations

    # Track state
    state = {
        "last_run": datetime.now(timezone.utc).isoformat(),
        "articles_generated": len(articles),
        "niches": list(research.get("niches", {}).keys()),
    }
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)

    print(f"[GENERATOR] Cycle complete: {len(articles)} articles generated")
    return articles


if __name__ == "__main__":
    run_generation_cycle()
