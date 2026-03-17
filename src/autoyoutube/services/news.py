from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from typing import Any

import feedparser
import requests
import trafilatura

from autoyoutube.config import Settings, load_json_config
from autoyoutube.models import NewsItem
from autoyoutube.utils import unique_preserve_order


LOGGER = logging.getLogger(__name__)


@dataclass(slots=True)
class FeedDefinition:
    name: str
    url: str
    category: str
    trust_weight: float


class NewsCollector:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        feed_rows = load_json_config(settings.config_dir / "news_feeds.json")
        self.feeds = [FeedDefinition(**row) for row in feed_rows]
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "AutoYouTubeBot/0.1 (+https://youtube.com)",
                "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7",
            }
        )

    def collect(self) -> list[NewsItem]:
        window_start = datetime.now(timezone.utc) - timedelta(hours=self.settings.news_lookback_hours)
        collected: list[NewsItem] = []
        for feed in self.feeds:
            try:
                entries = feedparser.parse(feed.url).entries
            except Exception as exc:
                LOGGER.warning("Failed to read feed %s: %s", feed.url, exc)
                continue

            for entry in entries:
                item = self._entry_to_news(feed, entry)
                if not item:
                    continue
                if item.published_at < window_start:
                    continue
                collected.append(item)

        deduped = self._dedupe(collected)
        ranked = self._rank(deduped)
        top_items = ranked[: self.settings.top_news_count]
        for item in top_items:
            item.body = self._extract_article_text(item.link) or item.summary
        return top_items

    def _entry_to_news(self, feed: FeedDefinition, entry: dict[str, Any]) -> NewsItem | None:
        title = (entry.get("title") or "").strip()
        link = (entry.get("link") or "").strip()
        if not title or not link:
            return None

        published_at = self._parse_datetime(entry)
        if not published_at:
            return None

        summary = re.sub(r"<[^>]+>", " ", entry.get("summary", "") or "")
        summary = re.sub(r"\s+", " ", summary).strip()
        return NewsItem(
            source=feed.name,
            category=feed.category,
            title=title,
            link=link,
            published_at=published_at.astimezone(timezone.utc),
            summary=summary,
            trust_weight=feed.trust_weight,
        )

    def _parse_datetime(self, entry: dict[str, Any]) -> datetime | None:
        candidates = [
            entry.get("published"),
            entry.get("updated"),
            entry.get("pubDate"),
        ]
        for candidate in candidates:
            if not candidate:
                continue
            try:
                parsed = parsedate_to_datetime(candidate)
                if parsed.tzinfo is None:
                    parsed = parsed.replace(tzinfo=timezone.utc)
                return parsed
            except (TypeError, ValueError, IndexError):
                continue

        if "published_parsed" in entry and entry["published_parsed"]:
            try:
                return datetime(*entry["published_parsed"][:6], tzinfo=timezone.utc)
            except Exception:
                return None
        return None

    def _dedupe(self, items: list[NewsItem]) -> list[NewsItem]:
        seen: set[str] = set()
        deduped: list[NewsItem] = []
        for item in sorted(items, key=lambda current: current.published_at, reverse=True):
            key = item.link.split("?")[0]
            headline_key = item.title.lower()
            if key in seen or headline_key in seen:
                continue
            seen.add(key)
            seen.add(headline_key)
            deduped.append(item)
        return deduped

    def _rank(self, items: list[NewsItem]) -> list[NewsItem]:
        if not items:
            return []
        latest = max(item.published_at for item in items)
        for item in items:
            freshness_hours = max(0.0, (latest - item.published_at).total_seconds() / 3600.0)
            freshness = max(0.0, 1.0 - (freshness_hours / max(self.settings.news_lookback_hours, 1)))
            title_length_bonus = 0.05 if len(item.title) >= 28 else 0.0
            category_bonus = 0.05 if item.category == "global" else 0.03
            item.score = item.trust_weight * 0.7 + freshness * 0.25 + title_length_bonus + category_bonus
        return sorted(items, key=lambda current: current.score, reverse=True)

    def _extract_article_text(self, url: str) -> str:
        try:
            response = self.session.get(url, timeout=15)
            response.raise_for_status()
            extracted = trafilatura.extract(response.text, include_comments=False, include_tables=False)
            if not extracted:
                return ""
            lines = [line.strip() for line in extracted.splitlines() if line.strip()]
            unique_lines = unique_preserve_order(lines)
            return "\n".join(unique_lines[:10])
        except Exception as exc:
            LOGGER.info("Article extraction failed for %s: %s", url, exc)
            return ""
