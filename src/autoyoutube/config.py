from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


ROOT_DIR = Path(__file__).resolve().parents[2]
CONFIG_DIR = ROOT_DIR / "config"


@dataclass(slots=True)
class Settings:
    root_dir: Path
    config_dir: Path
    output_dir: Path
    tmp_dir: Path
    timezone: str
    log_level: str
    news_lookback_hours: int
    top_news_count: int
    top_stock_count: int
    short_duration_seconds: int
    openai_api_key: str | None
    openai_model: str
    openai_base_url: str | None
    pexels_api_key: str | None
    voice_name: str
    bgm_path: Path | None
    youtube_client_secrets: Path | None
    youtube_token_file: Path | None
    youtube_category_id: str
    youtube_privacy_status: str


def _env(name: str, default: str | None = None) -> str | None:
    value = os.getenv(name, default)
    if value == "":
        return default
    return value


def load_settings() -> Settings:
    load_dotenv(ROOT_DIR / ".env")
    output_dir = Path(_env("OUTPUT_DIR", str(ROOT_DIR / "output")) or ROOT_DIR / "output")
    tmp_dir = Path(_env("TMP_DIR", str(ROOT_DIR / "tmp")) or ROOT_DIR / "tmp")
    bgm_raw = _env("BGM_PATH")
    client_secret_raw = _env("YOUTUBE_CLIENT_SECRETS")
    token_raw = _env("YOUTUBE_TOKEN_FILE", str(ROOT_DIR / "token.json"))

    return Settings(
        root_dir=ROOT_DIR,
        config_dir=CONFIG_DIR,
        output_dir=output_dir,
        tmp_dir=tmp_dir,
        timezone=_env("TIMEZONE", "Asia/Seoul") or "Asia/Seoul",
        log_level=_env("LOG_LEVEL", "INFO") or "INFO",
        news_lookback_hours=int(_env("NEWS_LOOKBACK_HOURS", "24") or "24"),
        top_news_count=int(_env("TOP_NEWS_COUNT", "8") or "8"),
        top_stock_count=int(_env("TOP_STOCK_COUNT", "6") or "6"),
        short_duration_seconds=int(_env("SHORT_DURATION_SECONDS", "58") or "58"),
        openai_api_key=_env("OPENAI_API_KEY"),
        openai_model=_env("OPENAI_MODEL", "gpt-4o-mini") or "gpt-4o-mini",
        openai_base_url=_env("OPENAI_BASE_URL"),
        pexels_api_key=_env("PEXELS_API_KEY"),
        voice_name=_env("VOICE_NAME", "ko-KR-SunHiNeural") or "ko-KR-SunHiNeural",
        bgm_path=Path(bgm_raw) if bgm_raw else None,
        youtube_client_secrets=Path(client_secret_raw) if client_secret_raw else None,
        youtube_token_file=Path(token_raw) if token_raw else None,
        youtube_category_id=_env("YOUTUBE_CATEGORY_ID", "25") or "25",
        youtube_privacy_status=_env("YOUTUBE_PRIVACY_STATUS", "private") or "private",
    )


def configure_logging(level: str) -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


def load_json_config(path: Path) -> dict | list:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)
