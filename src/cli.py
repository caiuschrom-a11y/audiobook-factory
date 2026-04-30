"""audiobook-factory CLI."""

from __future__ import annotations

from pathlib import Path

import click

from .chapterize import split_for_tts, split_into_chapters
from .narrate import elevenlabs_tts, stitch_mp3s
from .sources import fetch_gutenberg


@click.group()
def cli() -> None:
    """Audiobook factory: text → chapters → TTS → MP3."""


@cli.command(name="fetch")
@click.argument("gutenberg_id", type=int)
@click.option("--out", type=click.Path(path_type=Path), required=True)
def fetch(gutenberg_id: int, out: Path) -> None:
    """Pull a Project Gutenberg book to a text file."""
    text = fetch_gutenberg(gutenberg_id)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    click.echo(f"wrote {len(text):,} chars to {out}")


@cli.command(name="chapterize")
@click.argument("text_file", type=click.Path(exists=True, path_type=Path))
def chapterize_cmd(text_file: Path) -> None:
    """List chapters detected in a text file."""
    text = text_file.read_text(encoding="utf-8")
    chs = split_into_chapters(text)
    for c in chs:
        click.echo(f"  ch{c.number:3d}  {c.title[:60]:60s}  {c.word_count:7,d} words")


@cli.command(name="narrate-chapter")
@click.option("--text-file", type=click.Path(exists=True, path_type=Path), required=True)
@click.option("--chapter", type=int, required=True, help="1-indexed chapter number")
@click.option("--voice-id", required=True, help="ElevenLabs voice ID")
@click.option("--out", type=click.Path(path_type=Path), required=True)
def narrate_chapter(text_file: Path, chapter: int, voice_id: str, out: Path) -> None:
    """Generate MP3 for a single chapter."""
    text = text_file.read_text(encoding="utf-8")
    chs = split_into_chapters(text)
    if chapter < 1 or chapter > len(chs):
        click.echo(f"chapter {chapter} out of range (1..{len(chs)})", err=True)
        raise SystemExit(1)
    ch = chs[chapter - 1]
    chunks = split_for_tts(ch.text)

    tmp_dir = out.parent / "_chunks"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    parts: list[Path] = []
    for i, chunk in enumerate(chunks):
        click.echo(f"  TTS chunk {i+1}/{len(chunks)} ({len(chunk):,} chars)")
        audio = elevenlabs_tts(text=chunk, voice_id=voice_id)
        p = tmp_dir / f"{out.stem}-{i:03d}.mp3"
        p.write_bytes(audio)
        parts.append(p)

    stitch_mp3s(parts, out)
    click.echo(f"wrote chapter MP3: {out}")


if __name__ == "__main__":
    cli()
