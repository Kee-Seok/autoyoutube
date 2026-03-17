from __future__ import annotations

import asyncio
from pathlib import Path

import edge_tts

from autoyoutube.config import Settings
from autoyoutube.models import TTSResult


class TTSService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def synthesize(self, text: str, output_dir: Path) -> TTSResult:
        audio_path = output_dir / "narration.mp3"
        subtitle_path = output_dir / "subtitles.srt"
        duration = asyncio.run(self._synthesize_async(text, audio_path, subtitle_path))
        return TTSResult(audio_path=audio_path, subtitle_path=subtitle_path, duration_seconds=duration)

    async def _synthesize_async(self, text: str, audio_path: Path, subtitle_path: Path) -> float:
        communicate = edge_tts.Communicate(text, self.settings.voice_name)
        submaker = edge_tts.SubMaker()
        last_end = 0

        with audio_path.open("wb") as handle:
            async for chunk in communicate.stream():
                chunk_type = chunk["type"]
                if chunk_type == "audio":
                    handle.write(chunk["data"])
                    continue
                if chunk_type == "WordBoundary":
                    offset = int(chunk["offset"])
                    duration = int(chunk["duration"])
                    text_chunk = chunk["text"]
                    submaker.create_sub((offset, duration), text_chunk)
                    last_end = max(last_end, offset + duration)

        subtitle_path.write_text(submaker.generate_subs(), encoding="utf-8")
        return last_end / 10_000_000 if last_end else 0.0

