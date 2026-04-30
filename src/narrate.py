"""Narration: send text chunks to ElevenLabs, stitch the resulting MP3s.

For local TTS (free), swap in Coqui-TTS or Piper. Interface is the same.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential


@retry(stop=stop_after_attempt(2), wait=wait_exponential(min=1, max=4))
def elevenlabs_tts(*, text: str, voice_id: str, api_key: str | None = None) -> bytes:
    """Single ElevenLabs TTS call. Returns MP3 bytes."""
    api_key = api_key or os.environ.get("ELEVENLABS_API_KEY")
    if not api_key:
        raise RuntimeError("ELEVENLABS_API_KEY not set")

    with httpx.Client(timeout=120.0) as c:
        r = c.post(
            f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}",
            headers={"xi-api-key": api_key, "Content-Type": "application/json", "Accept": "audio/mpeg"},
            json={
                "text": text,
                "model_id": "eleven_multilingual_v2",
                "voice_settings": {"stability": 0.55, "similarity_boost": 0.75},
            },
        )
        r.raise_for_status()
        return r.content


def stitch_mp3s(parts: list[Path], out: Path) -> Path:
    """Concatenate MP3 chunk files into a single chapter MP3 via ffmpeg."""
    out.parent.mkdir(parents=True, exist_ok=True)
    list_file = out.with_suffix(".concat.txt")
    list_file.write_text("\n".join(f"file '{p.as_posix()}'" for p in parts), encoding="utf-8")
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(list_file),
         "-c", "copy", str(out)],
        check=True,
    )
    list_file.unlink(missing_ok=True)
    return out
