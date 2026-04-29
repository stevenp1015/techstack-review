"""
Site Builder — Phase 3 of the Content Monetization Pipeline
Takes generated articles and builds a deployable static site.

Output: HTML/CSS site in build/ directory, ready for GitHub Pages.
"""

import json
import shutil
from pathlib import Path
from datetime import datetime, timezone

ARTICLES_DIR = Path(__file__).resolve().parent.parent / "data" / "articles"
BUILD_DIR = Path(__file__).resolve().parent.parent / "build"
TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
SITE_TITLE = "TechStack Review — Honest AI Tool Reviews & Guides"
SITE_DESCRIPTION = "In-depth reviews, comparisons, and guides for AI productivity tools, developer tools, and automation software."


def ensure_build_dir():
    """Create clean build directory."""
    if BUILD_DIR.exists():
        shutil.rmtree(BUILD_DIR)
    BUILD_DIR.mkdir(parents=True)
    (BUILD_DIR / "articles").mkdir()


def load_articles() -> list[dict]:
    """Load all generated articles, sorted newest first."""
    articles = []
    for f in sorted(ARTICLES_DIR.glob("*.json"), reverse=True):
        with open(f) as fh:
            article = json.load(fh)
        article["_file"] = f.stem
        articles.append(article)
    return articles


def build_index_html(articles: list[dict]) -> str:
    """Build the homepage with article listings."""
    cards_html = ""
    for art in articles:
        slug = art["_file"]
        title = art["title"]
        niche = art["niche"].replace("_", " ").title()
        art_type = art["type"].title()
        cards_html += f"""
        <article class="card">
            <div class="card-meta">{niche} · {art_type}</div>
            <h2><a href="articles/{slug}.html">{title}</a></h2>
            <p>In-depth review and analysis of the latest tools and strategies in {niche}.</p>
            <a href="articles/{slug}.html" class="read-more">Read Review →</a>
        </article>"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{SITE_TITLE}</title>
    <meta name="description" content="{SITE_DESCRIPTION}">
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
               line-height: 1.7; color: #1a1a2e; background: #f8f9fa; }}
        .container {{ max-width: 900px; margin: 0 auto; padding: 0 20px; }}
        header {{ background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
                  color: white; padding: 60px 0 40px; margin-bottom: 40px; }}
        header h1 {{ font-size: 2.2rem; margin-bottom: 10px; }}
        header p {{ opacity: 0.85; font-size: 1.1rem; }}
        .cards {{ display: flex; flex-direction: column; gap: 24px; padding-bottom: 60px; }}
        .card {{ background: white; border-radius: 12px; padding: 28px;
                 box-shadow: 0 2px 8px rgba(0,0,0,0.06); transition: transform 0.2s, box-shadow 0.2s; }}
        .card:hover {{ transform: translateY(-2px); box-shadow: 0 4px 16px rgba(0,0,0,0.1); }}
        .card-meta {{ font-size: 0.8rem; color: #6c757d; text-transform: uppercase; letter-spacing: 1px;
                     margin-bottom: 8px; }}
        .card h2 {{ font-size: 1.4rem; margin-bottom: 10px; }}
        .card h2 a {{ color: #1a1a2e; text-decoration: none; }}
        .card h2 a:hover {{ color: #0f3460; text-decoration: underline; }}
        .card p {{ color: #495057; margin-bottom: 14px; }}
        .read-more {{ color: #0f3460; font-weight: 600; text-decoration: none; font-size: 0.9rem; }}
        .read-more:hover {{ text-decoration: underline; }}
        footer {{ text-align: center; padding: 30px; color: #6c757d; font-size: 0.85rem;
                  border-top: 1px solid #dee2e6; }}
    </style>
</head>
<body>
<header>
    <div class="container">
        <h1>TechStack Review</h1>
        <p>Honest, in-depth reviews of AI tools, developer software, and productivity systems.</p>
    </div>
</header>
<main class="container">
    <div class="cards">
        {cards_html}
    </div>
</main>
<footer>
    <p>TechStack Review © {datetime.now(timezone.utc).year} · Independent reviews powered by research</p>
</footer>
</body>
</html>"""


def build_article_page(article: dict) -> str:
    """Build a standalone article page."""
    title = article["title"]
    body = article["body"]
    niche = article["niche"].replace("_", " ").title()
    art_type = article["type"].title()

    # Extract the article content from the <article> tags
    article_content = body
    if "<article>" in body:
        article_content = body[body.index("<article>") + len("<article>"):]
        if "</article>" in article_content:
            article_content = article_content[:article_content.index("</article>")]

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title} — TechStack Review</title>
    <meta name="description" content="{title}">
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
               line-height: 1.8; color: #1a1a2e; background: #f8f9fa; }}
        .container {{ max-width: 750px; margin: 0 auto; padding: 0 20px; }}
        nav {{ background: #1a1a2e; color: white; padding: 14px 0; }}
        nav .container {{ display: flex; justify-content: space-between; align-items: center; }}
        nav a {{ color: white; text-decoration: none; opacity: 0.85; }}
        nav a:hover {{ opacity: 1; }}
        article {{ background: white; border-radius: 12px; padding: 40px; margin: 40px 0;
                   box-shadow: 0 2px 8px rgba(0,0,0,0.06); }}
        article h1 {{ font-size: 2rem; margin-bottom: 8px; line-height: 1.3; }}
        article .meta {{ color: #6c757d; font-size: 0.9rem; margin-bottom: 30px; }}
        article h2 {{ font-size: 1.5rem; margin: 32px 0 12px; color: #16213e; }}
        article h3 {{ font-size: 1.2rem; margin: 24px 0 10px; color: #16213e; }}
        article p {{ margin-bottom: 16px; color: #2d3748; }}
        article ul, article ol {{ margin: 0 0 16px 24px; }}
        article li {{ margin-bottom: 6px; color: #2d3748; }}
        article table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
        article th, article td {{ padding: 10px 14px; text-align: left; border-bottom: 1px solid #dee2e6; }}
        article th {{ background: #f1f3f5; font-weight: 600; }}
        article a {{ color: #0f3460; }}
        footer {{ text-align: center; padding: 30px; color: #6c757d; font-size: 0.85rem;
                  border-top: 1px solid #dee2e6; margin-top: 40px; }}
    </style>
</head>
<body>
<nav>
    <div class="container">
        <a href="../index.html">← TechStack Review</a>
        <span>{niche}</span>
    </div>
</nav>
<main class="container">
    <article>
        <h1>{title}</h1>
        <div class="meta">{niche} · {art_type} · Updated {datetime.now(timezone.utc).strftime('%B %d, %Y')}</div>
        {article_content}
    </article>
</main>
<footer>
    <p>TechStack Review © {datetime.now(timezone.utc).year}</p>
</footer>
</body>
</html>"""


def build_site():
    """Full build pipeline."""
    print("[BUILDER] Starting site build...")
    ensure_build_dir()

    articles = load_articles()
    print(f"[BUILDER] Loaded {len(articles)} articles")

    # Build index
    index_html = build_index_html(articles)
    with open(BUILD_DIR / "index.html", "w") as f:
        f.write(index_html)
    print("[BUILDER] Built index.html")

    # Build article pages
    for art in articles:
        slug = art["_file"]
        page_html = build_article_page(art)
        with open(BUILD_DIR / "articles" / f"{slug}.html", "w") as f:
            f.write(page_html)

    print(f"[BUILDER] Built {len(articles)} article pages")
    print(f"[BUILDER] Site ready at {BUILD_DIR}")
    return BUILD_DIR


if __name__ == "__main__":
    build_site()
