import argparse
import json
import re
from pathlib import Path

HEADING = re.compile(r"^(#{1,3}) (.+)$")
MAX_CHARS = 2000


def strip_preamble(markdown: str) -> str:
    """Drop anything before the page's first '# ' title (e.g. Mintlify's llms.txt note)."""
    if markdown.startswith("# "):
        return markdown
    start = markdown.find("\n# ")
    return markdown[start + 1:] if start != -1 else markdown


def add_section(sections: list[dict], headings: list[str], lines: list[str]) -> None:
    """Store the lines collected so far as one section, if they aren't empty."""
    text = "\n".join(lines).strip()
    if text:
        sections.append({"headings": list(headings), "text": text})


def split_by_headings(markdown: str) -> list[dict]:
    """Cut a page into sections, one per heading, keeping the heading path."""
    sections, headings, lines = [], [], []
    in_code = False
    for line in markdown.splitlines():
        if line.startswith("```"):
            in_code = not in_code
        match = None if in_code else HEADING.match(line)
        if match:
            add_section(sections, headings, lines)
            level = len(match.group(1))
            headings = headings[: level - 1] + [match.group(2).strip()]
            lines = []
        else:
            lines.append(line)
    add_section(sections, headings, lines)
    return sections


def split_long(text: str, max_chars: int = MAX_CHARS) -> list[str]:
    """Split a section that is too long into pieces, on paragraph boundaries."""
    if len(text) <= max_chars:
        return [text]
    pieces, current = [], ""
    for paragraph in text.split("\n\n"):
        if current and len(current) + len(paragraph) > max_chars:
            pieces.append(current.strip())
            current = ""
        current += paragraph + "\n\n"
    if current.strip():
        pieces.append(current.strip())
    return pieces


def chunk_page(file: Path, base_url: str) -> list[dict]:
    """Turn one downloaded Markdown page into a list of chunks with metadata."""
    markdown = strip_preamble(file.read_text(encoding="utf-8"))
    url = base_url.rstrip("/") + "/" + file.name.replace("__", "/")
    chunks = []
    for section in split_by_headings(markdown):
        breadcrumb = " > ".join(section["headings"])
        for piece in split_long(section["text"]):
            chunks.append({
                "id": f"{file.stem}#{len(chunks)}",
                "url": url,
                "title": section["headings"][0] if section["headings"] else file.stem,
                "headings": section["headings"],
                "text": f"{breadcrumb}\n\n{piece}" if breadcrumb else piece,
            })
    return chunks


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Split downloaded pages into chunks")
    parser.add_argument("base_url", help="e.g. https://docs.example.com")
    parser.add_argument("--in-dir", default="data/raw")
    parser.add_argument("--out", default="data/chunks.jsonl")
    args = parser.parse_args()

    all_chunks = []
    for file in sorted(Path(args.in_dir).glob("*.md")):
        all_chunks.extend(chunk_page(file, args.base_url))

    with open(args.out, "w", encoding="utf-8") as f:
        for chunk in all_chunks:
            f.write(json.dumps(chunk, ensure_ascii=False) + "\n")

    sizes = [len(c["text"]) for c in all_chunks]
    print(f"{len(all_chunks)} chunks written to {args.out}")
    print(f"Average size: {sum(sizes) // len(sizes)} chars, max: {max(sizes)}")
    print("\nExample chunk:\n" + all_chunks[0]["text"][:400])
