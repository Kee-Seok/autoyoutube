from __future__ import annotations

import logging
from pathlib import Path

from autoyoutube.config import Settings
from autoyoutube.models import PipelineArtifacts
from autoyoutube.services.assets import AssetService
from autoyoutube.services.markets import MarketCollector
from autoyoutube.services.news import NewsCollector
from autoyoutube.services.script_writer import ScriptWriter
from autoyoutube.services.tts import TTSService
from autoyoutube.services.video import VideoAssembler
from autoyoutube.services.youtube_uploader import YouTubeUploader
from autoyoutube.utils import ensure_dir, now_local, safe_filename, write_json


LOGGER = logging.getLogger(__name__)


class AutoYouTubePipeline:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.news = NewsCollector(settings)
        self.markets = MarketCollector(settings)
        self.writer = ScriptWriter(settings)
        self.assets = AssetService(settings)
        self.tts = TTSService(settings)
        self.video = VideoAssembler(settings)
        self.youtube = YouTubeUploader(settings)

    def run(self, upload: bool = False) -> PipelineArtifacts:
        run_dir = self._create_run_dir()

        news_items = self.news.collect()
        index_snapshots = self.markets.collect_indexes()
        stock_snapshots = self.markets.collect_notable_stocks(news_items)
        package = self.writer.build(news_items, index_snapshots, stock_snapshots)

        script_path = run_dir / "script.json"
        metadata_path = run_dir / "metadata.json"
        write_json(script_path, package.to_dict())

        prepared_scenes = self.assets.prepare_scene_assets(package.scenes, run_dir)
        tts_result = self.tts.synthesize(package.full_script, run_dir)
        video_path = self.video.render(
            scenes=prepared_scenes,
            audio_path=tts_result.audio_path,
            subtitle_path=tts_result.subtitle_path,
            output_dir=run_dir,
            total_duration_seconds=tts_result.duration_seconds or self.settings.short_duration_seconds,
        )

        metadata_payload = {
            "title": package.title,
            "description": package.description,
            "tags": package.tags,
            "sources_to_credit": package.sources_to_credit,
            "disclaimer": package.disclaimer,
            "video_path": str(video_path),
        }
        write_json(metadata_path, metadata_payload)

        upload_url = self.youtube.upload(video_path, package) if upload else None
        manifest_path = run_dir / "manifest.json"
        write_json(
            manifest_path,
            {
                "run_dir": str(run_dir),
                "script_path": str(script_path),
                "narration_path": str(tts_result.audio_path),
                "subtitle_path": str(tts_result.subtitle_path),
                "video_path": str(video_path),
                "metadata_path": str(metadata_path),
                "upload_url": upload_url,
            },
        )
        return PipelineArtifacts(
            run_dir=run_dir,
            script_path=script_path,
            narration_path=tts_result.audio_path,
            subtitle_path=tts_result.subtitle_path,
            video_path=video_path,
            metadata_path=metadata_path,
            manifest_path=manifest_path,
            upload_url=upload_url,
        )

    def auth_youtube(self) -> None:
        self.youtube.ensure_authenticated()

    def _create_run_dir(self) -> Path:
        timestamp = now_local(self.settings.timezone).strftime("%Y%m%d_%H%M%S")
        folder_name = safe_filename(f"run_{timestamp}")
        return ensure_dir(self.settings.output_dir / folder_name)
