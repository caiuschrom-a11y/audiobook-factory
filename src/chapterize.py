"""Chunk a long text into chapters + per-chapter narration-friendly chunks.

Audio narration runs ~150 words per minute. ElevenLabs has a 5000-char
per-call limit; we split the chapter on sentence boundaries to fit.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

CHAPTER_HEADERS = re.compile(r"^\s*(chapter|book|part)\s+([IVXLCDM\d]+|one|two|three|four|five|six|seven|eight|nine|ten)\b",
                             re.IGNORECASE | re.MULTILINE)


@dataclass
class Chapter:
    number: int
    title: str
    text: str
    word_count: int


def split_into_chapters(text: str) -> list[Chapter]:
    """Segment by 'Chapter N' / 'Book N' / 'Part N' headers."""
    matches = list(CHAPTER_HEADERS.finditer(text))
    if not matches:
        # No chapter markers — treat the whole thing as one chapter
        return [Chapter(number=1, title="(Full text)", text=text.strip(),
                        word_count=len(text.split()))]

    chapters: list[Chapter] = []
    for i, m in enumerate(matches):
        title_line_end = text.find("\n", m.end())
        title = text[m.start():title_line_end if title_line_end > 0 else m.end()].strip()
        body_start = title_line_end + 1 if title_line_end > 0 else m.end()
        body_end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[body_start:body_end].strip()
        chapters.append(Chapter(
            number=i + 1, title=title, text=body, word_count=len(body.split()),
        ))
    return chapters


_SENT_RE = re.compile(r"(?<=[.!?])\s+")


def split_for_tts(text: str, *, max_chars: int = 4500) -> list[str]:
    """Split a chapter into TTS-sized chunks on sentence boundaries.

    ElevenLabs hard-limits at 5000 chars; we leave headroom for prosody tags.
    """
    sents = _SENT_RE.split(text)
    chunks: list[str] = []
    current = ""
    for s in sents:
        if not s.strip():
            continue
        candidate = (current + " " + s).strip() if current else s.strip()
        if len(candidate) > max_chars and current:
            chunks.append(current)
            current = s.strip()
        else:
            current = candidate
    if current:
        chunks.append(current)
    return chunks
