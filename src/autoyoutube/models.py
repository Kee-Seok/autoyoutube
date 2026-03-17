from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class NewsItem:
    source: str
    category: str
    title: str
    link: str
    published_at: datetime
    summary: str = ""
    body: str = ""
    trust_weight: float = 0.0
    score: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["published_at"] = self.published_at.isoformat()
        return payload


@dataclass(slots=True)
class StockSnapshot:
    ticker: str
    label: str
    market: str
    price: float
    previous_close: float
    change_percent: float
    volume: int | None = None
    currency: str | None = None
    reasons: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class ScenePlan:
    narration: str
    overlay_text: str
    search_query: str
    duration_seconds: float
    asset_path: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class ScriptPackage:
    title: str
    intro_hook: str
    full_script: str
    thumbnail_text: str
    description: str
    tags: list[str]
    scenes: list[ScenePlan]
    sources_to_credit: list[str]
    disclaimer: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "intro_hook": self.intro_hook,
            "full_script": self.full_script,
            "thumbnail_text": self.thumbnail_text,
            "description": self.description,
            "tags": self.tags,
            "scenes": [scene.to_dict() for scene in self.scenes],
            "sources_to_credit": self.sources_to_credit,
            "disclaimer": self.disclaimer,
        }


@dataclass(slots=True)
class TTSResult:
    audio_path: Path
    subtitle_path: Path
    duration_seconds: float


@dataclass(slots=True)
class PipelineArtifacts:
    run_dir: Path
    script_path: Path
    narration_path: Path
    subtitle_path: Path
    video_path: Path
    metadata_path: Path
    manifest_path: Path
    upload_url: str | None = None

