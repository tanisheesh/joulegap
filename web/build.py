"""Build the landing page: `uv run python -m web.build`. The output goes to web/dist."""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from collections.abc import Sequence
from html import escape
from pathlib import Path
from string import Template

from web.card import draw_card
from web.charts import draw_map
from web.data import default_rows, facts, read_rows
from web.tables import comparison_table, pattern_table, waiting_table

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
DEFAULT_URL = "https://tanisheesh.github.io/joulegap"
REPOSITORY = "https://github.com/tanisheesh/joulegap"
UPDATED = "2026-12-28"

# file name: (title, description, robots). The 404 page can be served at any depth.
PAGES = {
    "index.html": (
        "Does faster code use less energy? | joulegap",
        "90 code changes, timed and metered on one laptop. See when faster code also saves "
        "energy, when it does not, and measure your own programs.",
        "index, follow, max-image-preview:large",
    ),
    "privacy.html": (
        "Privacy | joulegap",
        "What the joulegap website and command-line tool do with data: no accounts, no cookies, "
        "no analytics, and no measurements sent anywhere.",
        "index, follow",
    ),
    "terms.html": (
        "Terms of use | joulegap",
        "The licence of the joulegap source code, what the published measurements can and cannot "
        "tell you, and how to get in touch.",
        "index, follow",
    ),
    "404.html": ("Page not found | joulegap", "This page does not exist.", "noindex"),
}

CRAWLERS = (
    "GPTBot",
    "OAI-SearchBot",
    "ChatGPT-User",
    "ClaudeBot",
    "PerplexityBot",
    "Google-Extended",
)


def _address(url: str, page: str) -> str:
    return f"{url}/" if page == "index.html" else f"{url}/{page}"


def _read(name: str) -> str:
    return (WEB / "pages" / name).read_text(encoding="utf-8")


def _content(results: Path) -> dict[str, str]:
    """Everything the page templates can use."""
    rows = read_rows(results)
    example = (ROOT / "results" / "examples" / "compare-primes.txt").read_text(encoding="utf-8")
    return facts(rows, results) | {
        "map_wide": draw_map(rows, width=760, height=520, name="wide"),
        "map_narrow": draw_map(rows, width=360, height=400, name="narrow"),
        "patterns": pattern_table(rows),
        "waiting": waiting_table(rows),
        "comparisons": comparison_table(rows),
        "example": escape(example.strip("\n")),
        "repo": REPOSITORY,
        "updated": UPDATED,
    }


def _write_crawler_files(out: Path, url: str, content: dict[str, str]) -> None:
    pages = [page for page in PAGES if page != "404.html"]
    places = "".join(
        f"<url><loc>{_address(url, page)}</loc><lastmod>{UPDATED}</lastmod></url>" for page in pages
    )
    (out / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{places}</urlset>\n',
        encoding="utf-8",
    )
    agents = "\n".join(f"User-agent: {name}" for name in CRAWLERS)
    (out / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\n\n{agents}\nAllow: /\n\nSitemap: {url}/sitemap.xml\n",
        encoding="utf-8",
    )
    values = content | {"url": url}
    text = Template(_read("llms.txt")).substitute(values)
    (out / "llms.txt").write_text(text, encoding="utf-8")


def build(out: Path, url: str = DEFAULT_URL, indexnow_key: str = "") -> None:
    """Write the whole site to `out`, which is emptied first if an earlier build made it."""
    url = url.rstrip("/")
    if not url.startswith(("https://", "http://localhost")):
        raise ValueError(f"the site address must start with https://, not '{url}'")
    if out.exists():
        if any(out.iterdir()) and not (out / "index.html").exists():
            raise ValueError(f"{out} has files that are not from an earlier build")
        shutil.rmtree(out)
    shutil.copytree(WEB / "static", out)
    shutil.copy(ROOT / "docs" / "assets" / "logo.svg", out / "logo.svg")
    content = _content(ROOT / "results" / "main")
    layout = Template(_read("layout.html"))
    for page, (title, description, robots) in PAGES.items():
        values = content | {
            "title": title,
            "description": description,
            "robots": robots,
            "url": url,
            "address": _address(url, page),
            "base": f"{url}/" if page == "404.html" else "",
        }
        body = Template(_read(page)).substitute(values)
        (out / page).write_text(layout.substitute(values | {"body": body}), encoding="utf-8")
    _write_crawler_files(out, url, content)
    draw_card(default_rows(read_rows(ROOT / "results" / "main")), content, out / "card.png")
    if indexnow_key.strip():
        (out / "indexnow-key.txt").write_text(indexnow_key.strip(), encoding="utf-8")


def main(arguments: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build the landing page.")
    parser.add_argument("--url", default=DEFAULT_URL, help="public address of the site")
    parser.add_argument("--out", type=Path, default=WEB / "dist")
    options = parser.parse_args(arguments)
    try:
        build(options.out, options.url, os.environ.get("INDEXNOW_KEY", ""))
    except (OSError, ValueError) as error:
        print(f"web.build: {error}", file=sys.stderr)
        return 1
    print(f"Built {options.out} for {options.url}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
