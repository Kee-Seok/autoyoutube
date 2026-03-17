from __future__ import annotations

import logging
import subprocess
from pathlib import Path

from imageio_ffmpeg import get_ffmpeg_exe

from autoyoutube.config import Settings
from autoyoutube.models import ScenePlan
from autoyoutube.utils import ffmpeg_escape, scale_durations


LOGGER = logging.getLogger(__name__)


class VideoAssembler:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.ffmpeg = get_ffmpeg_exe()

    def render(
        self,
        scenes: list[ScenePlan],
        audio_path: Path,
        subtitle_path: Path,
        output_dir: Path,
        total_duration_seconds: float,
    ) -> Path:
        clips_dir = output_dir / "clips"
        clips_dir.mkdir(parents=True, exist_ok=True)

        durations = scale_durations(total_duration_seconds or self.settings.short_duration_seconds, [scene.duration_seconds for scene in scenes])
        clip_paths: list[Path] = []
        for idx, (scene, duration) in enumerate(zip(scenes, durations, strict=False), start=1):
            clip_path = clips_dir / f"clip_{idx:02d}.mp4"
            self._make_clip(scene, clip_path, duration)
            clip_paths.append(clip_path)

        concat_list = output_dir / "concat.txt"
        concat_lines = []
        for path in clip_paths:
            normalized = str(path).replace("\\", "/")
            concat_lines.append(f"file '{normalized}'")
        concat_list.write_text(
            "\n".join(concat_lines),
            encoding="utf-8",
        )
        silent_video = output_dir / "video_silent.mp4"
        self._run(
            [
                self.ffmpeg,
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(concat_list),
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                str(silent_video),
            ]
        )

        final_output = output_dir / "shorts_final.mp4"
        subtitle_filter = (
            "subtitles='"
            + ffmpeg_escape(subtitle_path)
            + "':force_style='FontName=Malgun Gothic,FontSize=15,PrimaryColour=&H00FFFFFF,"
            "OutlineColour=&H00000000,BorderStyle=3,Outline=1,Shadow=0,BackColour=&H50000000,"
            "Alignment=2,MarginV=140'"
        )
        command = [
            self.ffmpeg,
            "-y",
            "-i",
            str(silent_video),
            "-i",
            str(audio_path),
            "-vf",
            subtitle_filter,
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "libx264",
            "-c:a",
            "aac",
            "-shortest",
            "-movflags",
            "+faststart",
            str(final_output),
        ]

        if self.settings.bgm_path and self.settings.bgm_path.exists():
            final_with_bgm = output_dir / "shorts_final_bgm.mp4"
            command = [
                self.ffmpeg,
                "-y",
                "-i",
                str(silent_video),
                "-i",
                str(audio_path),
                "-stream_loop",
                "-1",
                "-i",
                str(self.settings.bgm_path),
                "-filter_complex",
                "[1:a]volume=1.0[voice];[2:a]volume=0.08[bgm];[voice][bgm]amix=inputs=2:duration=first:dropout_transition=2[mix];"
                + f"[0:v]{subtitle_filter}[v]",
                "-map",
                "[v]",
                "-map",
                "[mix]",
                "-c:v",
                "libx264",
                "-c:a",
                "aac",
                "-shortest",
                "-movflags",
                "+faststart",
                str(final_with_bgm),
            ]
            self._run(command)
            return final_with_bgm

        self._run(command)
        return final_output

    def _make_clip(self, scene: ScenePlan, destination: Path, duration: float) -> None:
        asset_path = Path(scene.asset_path or "")
        if asset_path.suffix.lower() == ".mp4":
            command = [
                self.ffmpeg,
                "-y",
                "-stream_loop",
                "-1",
                "-i",
                str(asset_path),
                "-t",
                f"{duration:.2f}",
                "-vf",
                "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1",
                "-an",
                "-r",
                "30",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                str(destination),
            ]
            self._run(command)
            return

        command = [
            self.ffmpeg,
            "-y",
            "-loop",
            "1",
            "-i",
            str(asset_path),
            "-t",
            f"{duration:.2f}",
            "-vf",
            "scale=1080:1920,format=yuv420p",
            "-an",
            "-r",
            "30",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            str(destination),
        ]
        self._run(command)

    def _run(self, command: list[str]) -> None:
        LOGGER.info("Running ffmpeg step: %s", " ".join(command))
        completed = subprocess.run(command, capture_output=True, text=True)
        if completed.returncode != 0:
            raise RuntimeError(completed.stderr.strip() or "ffmpeg command failed")
