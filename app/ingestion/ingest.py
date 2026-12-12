import argparse
import re
import time
from pathlib import Path
from urllib.parse import urlparse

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


def url_to_filename(url: str) -> str:
    """Turn a page URL into a safe, unique file name."""
    path = urlparse(url).path.strip("/")
    return path.replace("/", "__")


def download_pages(pages: list[dict], out_dir: Path, delay: float = 0.2) -> int:
    """Save each page as a Markdown file. Skips files already downloaded."""
    out_dir.mkdir(parents=True, exist_ok=True)
    downloaded = 0
    with httpx.Client(timeout=30, follow_redirects=True) as client:
        for i, page in enumerate(pages, start=1):
            target = out_dir / url_to_filename(page["url"])
            if target.exists():
                continue
            try:
                response = client.get(page["url"])
                response.raise_for_status()
            except httpx.HTTPError as error:
                print(f"[{i}/{len(pages)}] skipped {page['url']}: {error}")
                continue
            target.write_text(response.text, encoding="utf-8")
            downloaded += 1
            print(f"[{i}/{len(pages)}] saved {target.name}")
            time.sleep(delay)
    return downloaded


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest a help center via llms.txt")
    parser.add_argument("base_url", help="e.g. https://docs.example.com")
    parser.add_argument("--out-dir", default="data/raw", help="where to save pages")
    args = parser.parse_args()

    all_pages = parse_links(fetch_llms_txt(args.base_url))
    pages = keep_user_docs(all_pages)
    print(f"{len(all_pages)} links found, {len(pages)} kept after filtering")

    count = download_pages(pages, Path(args.out_dir))
    print(f"Done: {count} new pages saved in {args.out_dir}")