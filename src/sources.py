"""Fetch source texts.

Project Gutenberg's full catalog is at:
  https://www.gutenberg.org/cache/epub/<id>/pg<id>.txt

Examples:
  Pride and Prejudice = 1342
  The Great Gatsby (US public domain since 2021) = 64317
  Walden = 205
"""

from __future__ import annotations

import re

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

USER_AGENT = "audiobook-factory/0.1 (research; Gutenberg)"


@retry(stop=stop_after_attempt(2), wait=wait_exponential(min=1, max=4))
def fetch_gutenberg(book_id: int) -> str:
    """Fetch a Project Gutenberg book's plain-text version."""
    url = f"https://www.gutenberg.org/cache/epub/{book_id}/pg{book_id}.txt"
    with httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=30.0) as c:
        r = c.get(url)
        r.raise_for_status()
        return _strip_gutenberg_boilerplate(r.text)


_START = re.compile(r"\*\*\* START OF (?:THE|THIS) PROJECT GUTENBERG.*?\*\*\*", re.IGNORECASE)
_END = re.compile(r"\*\*\* END OF (?:THE|THIS) PROJECT GUTENBERG.*?\*\*\*", re.IGNORECASE)


def _strip_gutenberg_boilerplate(text: str) -> str:
    start_m = _START.search(text)
    end_m = _END.search(text)
    if start_m and end_m:
        return text[start_m.end():end_m.start()].strip()
    return text.strip()
