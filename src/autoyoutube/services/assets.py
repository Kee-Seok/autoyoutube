from __future__ import annotations

import logging
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont

from autoyoutube.config import Settings
from autoyoutube.models import ScenePlan
from autoyoutube.utils import split_lines


LOGGER = logging.getLogger(__name__)


class AssetService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "AutoYouTubeBot/0.1"})

    def prepare_scene_assets(self, scenes: list[ScenePlan], output_dir: Path) -> list[ScenePlan]:
        assets_dir = output_dir / "assets"
        assets_dir.mkdir(parents=True, exist_ok=True)
        prepared: list[ScenePlan] = []
        for index, scene in enumerate(scenes, start=1):
            target = self._download_pexels_video(scene.search_query, assets_dir / f"scene_{index:02d}.mp4")
            if target is None:
                target = self._render_fallback_slide(scene, assets_dir / f"scene_{index:02d}.png")
            scene.asset_path = str(target)
            prepared.append(scene)
        return prepared

    def _download_pexels_video(self, query: str, destination: Path) -> Path | None:
        if not self.settings.pexels_api_key:
            return None

        try:
            response = self.session.get(
                "https://api.pexels.com/videos/search",
                headers={"Authorization": self.settings.pexels_api_key},
                params={"query": query, "per_page": 1, "orientation": "portrait"},
                timeout=20,
            )
            response.raise_for_status()
            videos = response.json().get("videos", [])
            if not videos:
                return None
            files = videos[0].get("video_files", [])
            mp4_files = [item for item in files if item.get("file_type") == "video/mp4"]
            if not mp4_files:
                return None
            selected = sorted(mp4_files, key=lambda item: item.get("width", 99999))[0]
            clip_response = self.session.get(selected["link"], timeout=60)
            clip_response.raise_for_status()
            destination.write_bytes(clip_response.content)
            return destination
        except Exception as exc:
            LOGGER.info("Pexels lookup failed for '%s': %s", query, exc)
            return None

    def _render_fallback_slide(self, scene: ScenePlan, destination: Path) -> Path:
        image = Image.new("RGB", (1080, 1920), color=(10, 24, 43))
        draw = ImageDraw.Draw(image)
        self._draw_gradient(draw)

        headline_font = self._load_font(88)
        body_font = self._load_font(46)
        small_font = self._load_font(34)

        draw.rounded_rectangle((84, 160, 996, 1310), radius=44, fill=(6, 19, 31))
        draw.text((92, 94), "AUTO ECONOMY SHORTS", font=small_font, fill=(255, 189, 89))
        self._draw_multiline(draw, scene.overlay_text, (110, 230), headline_font, 24, fill=(255, 255, 255))
        self._draw_multiline(draw, scene.narration, (110, 640), body_font, 18, fill=(210, 223, 237), max_chars=21)
        draw.rounded_rectangle((110, 1400, 970, 1528), radius=24, fill=(255, 189, 89))
        draw.text((150, 1432), "Today in Markets", font=small_font, fill=(27, 36, 49))
        image.save(destination)
        return destination

    def _draw_gradient(self, draw: ImageDraw.ImageDraw) -> None:
        for idx in range(1920):
            ratio = idx / 1920
            color = (
                int(12 + 50 * ratio),
                int(21 + 28 * ratio),
                int(43 + 80 * ratio),
            )
            draw.line((0, idx, 1080, idx), fill=color)

    def _draw_multiline(
        self,
        draw: ImageDraw.ImageDraw,
        text: str,
        position: tuple[int, int],
        font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
        spacing: int,
        fill: tuple[int, int, int],
        max_chars: int = 14,
    ) -> None:
        wrapped = "\n".join(split_lines(text, max_chars=max_chars))
        draw.multiline_text(position, wrapped, font=font, fill=fill, spacing=spacing)

    def _load_font(self, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
        candidates = [
            Path("C:/Windows/Fonts/malgunbd.ttf"),
            Path("C:/Windows/Fonts/malgun.ttf"),
            Path("C:/Windows/Fonts/arial.ttf"),
        ]
        for candidate in candidates:
            if candidate.exists():
                return ImageFont.truetype(str(candidate), size=size)
        return ImageFont.load_default()
