from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

import yfinance as yf

from autoyoutube.config import Settings, load_json_config
from autoyoutube.models import NewsItem, StockSnapshot


LOGGER = logging.getLogger(__name__)


@dataclass(slots=True)
class WatchItem:
    ticker: str
    label: str
    market: str
    aliases: list[str] | None = None


class MarketCollector:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        watchlists = load_json_config(settings.config_dir / "watchlists.json")
        self.indexes = [WatchItem(**row) for row in watchlists["indexes"]]
        self.stocks = [WatchItem(**row) for row in watchlists["stocks"]]

    def collect_indexes(self) -> list[StockSnapshot]:
        return self._collect_items(self.indexes)

    def collect_notable_stocks(self, news_items: list[NewsItem]) -> list[StockSnapshot]:
        snapshots = self._collect_items(self.stocks)
        for snapshot in snapshots:
            snapshot.reasons = self._match_news(snapshot, news_items)

        related = [item for item in snapshots if item.reasons]
        movers = sorted(snapshots, key=lambda current: abs(current.change_percent), reverse=True)
        combined = related + [item for item in movers if item not in related]
        return combined[: self.settings.top_stock_count]

    def _collect_items(self, items: list[WatchItem]) -> list[StockSnapshot]:
        results: list[StockSnapshot] = []
        for item in items:
            try:
                history = yf.Ticker(item.ticker).history(period="7d", interval="1d", auto_adjust=False)
            except Exception as exc:
                LOGGER.warning("Failed to fetch ticker %s: %s", item.ticker, exc)
                continue

            if history.empty or len(history.index) < 2:
                continue

            latest = history.iloc[-1]
            previous = history.iloc[-2]
            previous_close = float(previous["Close"])
            if previous_close == 0:
                continue

            price = float(latest["Close"])
            change_percent = ((price - previous_close) / previous_close) * 100
            volume_raw = latest.get("Volume")
            volume = int(volume_raw) if volume_raw is not None else None
            currency = self._currency_from_market(item.market)
            results.append(
                StockSnapshot(
                    ticker=item.ticker,
                    label=item.label,
                    market=item.market,
                    price=price,
                    previous_close=previous_close,
                    change_percent=change_percent,
                    volume=volume,
                    currency=currency,
                )
            )
        return results

    def _match_news(self, stock: StockSnapshot, news_items: list[NewsItem]) -> list[str]:
        reasons: list[str] = []
        watch_item = next((item for item in self.stocks if item.ticker == stock.ticker), None)
        aliases = watch_item.aliases if watch_item and watch_item.aliases else [stock.label]
        for article in news_items:
            haystack = " ".join([article.title, article.summary, article.body]).lower()
            if any(alias.lower() in haystack for alias in aliases):
                reasons.append(article.title)
        return reasons[:2]

    def _currency_from_market(self, market: str) -> str:
        return "KRW" if market == "KR" else "USD"
