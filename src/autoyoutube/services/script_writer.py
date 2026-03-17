from __future__ import annotations

import json
import logging
from typing import Any

from openai import OpenAI

from autoyoutube.config import Settings
from autoyoutube.models import NewsItem, ScenePlan, ScriptPackage, StockSnapshot
from autoyoutube.utils import format_percent, unique_preserve_order


LOGGER = logging.getLogger(__name__)

SCRIPT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "title": {"type": "string"},
        "intro_hook": {"type": "string"},
        "full_script": {"type": "string"},
        "thumbnail_text": {"type": "string"},
        "description": {"type": "string"},
        "tags": {"type": "array", "items": {"type": "string"}, "maxItems": 10},
        "sources_to_credit": {"type": "array", "items": {"type": "string"}, "maxItems": 10},
        "disclaimer": {"type": "string"},
        "scenes": {
            "type": "array",
            "minItems": 4,
            "maxItems": 8,
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "narration": {"type": "string"},
                    "overlay_text": {"type": "string"},
                    "search_query": {"type": "string"},
                    "duration_seconds": {"type": "number"},
                },
                "required": ["narration", "overlay_text", "search_query", "duration_seconds"],
            },
        },
    },
    "required": [
        "title",
        "intro_hook",
        "full_script",
        "thumbnail_text",
        "description",
        "tags",
        "sources_to_credit",
        "disclaimer",
        "scenes",
    ],
}


class ScriptWriter:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.client = None
        if settings.openai_api_key:
            kwargs: dict[str, Any] = {"api_key": settings.openai_api_key}
            if settings.openai_base_url:
                kwargs["base_url"] = settings.openai_base_url
            self.client = OpenAI(**kwargs)

    def build(
        self,
        news_items: list[NewsItem],
        index_snapshots: list[StockSnapshot],
        stock_snapshots: list[StockSnapshot],
    ) -> ScriptPackage:
        if self.client:
            try:
                return self._build_with_openai(news_items, index_snapshots, stock_snapshots)
            except Exception as exc:
                LOGGER.warning("OpenAI generation failed, falling back to template: %s", exc)
        return self._build_fallback(news_items, index_snapshots, stock_snapshots)

    def _build_with_openai(
        self,
        news_items: list[NewsItem],
        index_snapshots: list[StockSnapshot],
        stock_snapshots: list[StockSnapshot],
    ) -> ScriptPackage:
        article_payload = [
            {
                "source": item.source,
                "category": item.category,
                "title": item.title,
                "summary": item.summary,
                "body": item.body[:1400],
                "published_at": item.published_at.isoformat(),
            }
            for item in news_items
        ]
        index_payload = [item.to_dict() for item in index_snapshots]
        stock_payload = [item.to_dict() for item in stock_snapshots]

        response = self.client.responses.create(
            model=self.settings.openai_model,
            input=[
                {
                    "role": "system",
                    "content": (
                        "You are a Korean financial news shorts producer. "
                        "Write a fact-grounded 55-60 second Korean script using only the supplied data. "
                        "Do not invent figures, article details, or stock catalysts. "
                        "Keep the tone crisp and broadcast-ready. "
                        "Never present the content as financial advice."
                    ),
                },
                {
                    "role": "user",
                    "content": json.dumps(
                        {
                            "goal": "Create a Korean 1-minute YouTube Shorts script about today's global and Korean economy, plus notable stocks to watch.",
                            "instructions": [
                                "Prioritize the most important macro developments first, then connect them to markets.",
                                "Mention both domestic and overseas names when possible.",
                                "Keep the full script near 150-190 Korean words.",
                                "Make scene search_query concise and in English so it works well for stock-market B-roll search.",
                                "Description should be 2-4 short Korean lines, ready for YouTube.",
                                "Tags should be plain text hashtags without spaces where possible.",
                            ],
                            "target_duration_seconds": self.settings.short_duration_seconds,
                            "news": article_payload,
                            "indexes": index_payload,
                            "stocks": stock_payload,
                        },
                        ensure_ascii=False,
                    ),
                },
            ],
            text={
                "format": {
                    "type": "json_schema",
                    "name": "market_shorts_script",
                    "schema": SCRIPT_SCHEMA,
                    "strict": True,
                }
            },
            max_output_tokens=2200,
        )
        payload = json.loads(response.output_text)
        return self._payload_to_script(payload)

    def _build_fallback(
        self,
        news_items: list[NewsItem],
        index_snapshots: list[StockSnapshot],
        stock_snapshots: list[StockSnapshot],
    ) -> ScriptPackage:
        top_news = news_items[:3]
        top_stocks = stock_snapshots[:4]
        headline_summary = " / ".join(item.title for item in top_news) if top_news else "오늘 주요 경제 뉴스를 정리했습니다."
        index_summary = ", ".join(
            f"{item.label} {format_percent(item.change_percent)}" for item in index_snapshots[:3]
        )
        stock_summary = ", ".join(
            f"{item.label} {format_percent(item.change_percent)}" for item in top_stocks
        )
        intro = "오늘 시장, 한 문장으로 정리하면 불확실성 속에서 종목별 온도차가 더 커졌습니다."
        full_script = (
            f"{intro} 먼저 거시경제 이슈는 {headline_summary} 흐름이 핵심입니다. "
            f"주요 지수에서는 {index_summary} 움직임이 확인됐고, 종목 쪽에서는 {stock_summary} 흐름이 눈에 띕니다. "
            "특히 국내주는 반도체와 대형 성장주, 미국 시장은 AI와 빅테크 중심으로 체크할 필요가 있습니다. "
            "오늘은 뉴스와 가격 반응이 함께 나온 종목부터 우선순위를 두고 보시면 좋겠습니다. "
            "다만 단기 변동성이 큰 구간인 만큼 추격 매수보다는 일정과 재료 확인이 먼저입니다."
        )
        scenes = [
            ScenePlan(
                narration=intro,
                overlay_text="오늘 경제 한눈에",
                search_query="global economy city market screens",
                duration_seconds=8.0,
            ),
            ScenePlan(
                narration=f"거시경제 이슈는 {headline_summary}",
                overlay_text="핵심 뉴스 체크",
                search_query="breaking news economy newsroom charts",
                duration_seconds=12.0,
            ),
            ScenePlan(
                narration=f"지수 흐름은 {index_summary} 입니다.",
                overlay_text="지수 움직임",
                search_query="stock market data trading screen",
                duration_seconds=10.0,
            ),
            ScenePlan(
                narration=f"종목 쪽에서는 {stock_summary} 흐름이 눈에 띕니다.",
                overlay_text="주목 종목",
                search_query="semiconductor ai stocks trading floor",
                duration_seconds=14.0,
            ),
            ScenePlan(
                narration="오늘은 뉴스와 가격 반응이 함께 나온 종목부터 우선순위를 두고 보시면 좋겠습니다.",
                overlay_text="체크 포인트",
                search_query="investor analysis laptop finance",
                duration_seconds=8.0,
            ),
            ScenePlan(
                narration="다만 이 콘텐츠는 투자 권유가 아니며, 최종 판단 전에는 공시와 실적 일정을 함께 확인해 주세요.",
                overlay_text="투자 유의",
                search_query="financial risk warning market graph",
                duration_seconds=6.0,
            ),
        ]
        title = "오늘의 경제 브리핑 | 글로벌 이슈와 주목 종목"
        description = (
            "오늘자 국내외 경제 이슈와 주요 종목 흐름을 1분으로 정리했습니다.\n"
            "뉴스와 지수 반응을 함께 보며 체크 포인트만 압축했습니다.\n"
            "#경제뉴스 #미국증시 #국내증시 #주식브리핑"
        )
        tags = [
            "#경제뉴스",
            "#미국증시",
            "#국내증시",
            "#주식브리핑",
            "#쇼츠",
        ]
        sources = unique_preserve_order([item.source for item in top_news])
        return ScriptPackage(
            title=title,
            intro_hook=intro,
            full_script=full_script,
            thumbnail_text="오늘 경제\n핵심 요약",
            description=description,
            tags=tags,
            scenes=scenes,
            sources_to_credit=sources,
            disclaimer="본 콘텐츠는 정보 제공용이며 투자 조언이 아닙니다.",
        )

    def _payload_to_script(self, payload: dict[str, Any]) -> ScriptPackage:
        scenes = [ScenePlan(**scene) for scene in payload["scenes"]]
        return ScriptPackage(
            title=payload["title"],
            intro_hook=payload["intro_hook"],
            full_script=payload["full_script"],
            thumbnail_text=payload["thumbnail_text"],
            description=payload["description"],
            tags=unique_preserve_order(payload["tags"]),
            scenes=scenes,
            sources_to_credit=unique_preserve_order(payload["sources_to_credit"]),
            disclaimer=payload["disclaimer"],
        )
