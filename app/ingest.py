import argparse
import re

import httpx

LINK_PATTERN = re.compile(r"^- \[(?P<title>[^\]]+)\]\((?P<url>[^)]+)\)")


def fetch_llms_txt(base_url: str) -> str:
    """Download the llms.txt file published at the root of a docs site."""
    url = base_url.rstrip("/") + "/llms.txt"
    response = httpx.get(url, timeout=30, follow_redirects=True)
    response.raise_for_status()
    return response.text


def parse_links(llms_txt: str) -> list[dict]:
    """Extract every (title, url) pair from the llms.txt content."""
    pages = []
    for line in llms_txt.splitlines():
        match = LINK_PATTERN.match(line.strip())
        if match:
            pages.append({"title": match["title"], "url": match["url"]})
    return pages


def keep_user_docs(pages: list[dict]) -> list[dict]:
    """Drop developer API reference and anything that isn't a Markdown page."""
    return [
        p for p in pages
        if p["url"].endswith(".md") and "/api-reference/" not in p["url"]
    ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest a help center via llms.txt")
    parser.add_argument("base_url", help="e.g. https://docs.dust.tt")
    args = parser.parse_args()

    all_pages = parse_links(fetch_llms_txt(args.base_url))
    pages = keep_user_docs(all_pages)

    print(f"{len(all_pages)} links found, {len(pages)} kept after filtering")
    for p in pages[:5]:
        print(f"- {p['title']} → {p['url']}")
