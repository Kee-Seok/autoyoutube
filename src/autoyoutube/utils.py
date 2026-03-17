from __future__ import annotations

import json
import math
import re
from datetime import datetime
from pathlib import Path
from typing import Iterable
from zoneinfo import ZoneInfo


def now_local(timezone: str) -> datetime:
    return datetime.now(ZoneInfo(timezone))


def slugify(value: str) -> str:
    text = re.sub(r"[^\w\s-]", "", value, flags=re.UNICODE).strip().lower()
    return re.sub(r"[-\s]+", "-", text)[:80]


def ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def write_json(path: Path, payload: dict | list) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)


def clamp(value: float, min_value: float, max_value: float) -> float:
    return max(min_value, min(value, max_value))


def scale_durations(target_total: float, durations: Iterable[float]) -> list[float]:
    original = list(durations)
    total = sum(original)
    if not original:
        return []
    if total <= 0:
        chunk = target_total / len(original)
        return [chunk for _ in original]
    scale = target_total / total
    scaled = [max(2.5, round(item * scale, 2)) for item in original]
    diff = round(target_total - sum(scaled), 2)
    if scaled:
        scaled[-1] = round(max(2.5, scaled[-1] + diff), 2)
    return scaled


def sentence_chunks(text: str) -> list[str]:
    parts = [item.strip() for item in re.split(r"(?<=[.!?])\s+|\n+", text) if item.strip()]
    return parts if parts else [text.strip()]


def safe_filename(value: str, suffix: str = "") -> str:
    base = slugify(value) or "item"
    return f"{base}{suffix}"


def ffmpeg_escape(path: Path) -> str:
    text = str(path).replace("\\", "/")
    return text.replace(":", "\\:").replace("'", r"\'")


def format_percent(value: float) -> str:
    return f"{value:+.2f}%"


def round_even(value: int) -> int:
    return value if value % 2 == 0 else value + 1


def split_lines(text: str, max_chars: int = 18) -> list[str]:
    words = text.split()
    if not words:
        return [text]
    lines: list[str] = []
    current = ""
    for word in words:
        proposed = word if not current else f"{current} {word}"
        if len(proposed) <= max_chars:
            current = proposed
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def unique_preserve_order(items: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for item in items:
        key = item.strip()
        if not key or key in seen:
            continue
        seen.add(key)
        ordered.append(key)
    return ordered


def ceil_int(value: float) -> int:
    return int(math.ceil(value))
