"""Optional OpenMarket MCP export reader for GRIOS research.

Accepts metric_get structuredContent or its data object. No network calls are
made here. Values remain venue-specific and never enter the spot ranking.
"""
from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

UNITS = {
    "price": "USD", "rsi": "score_0_100", "atr": "USD",
    "funding_rate": "percent_per_8h", "open_interest": "USD",
    "open_interest_delta_pct": "percent_points", "volume": "USD",
}
MAX_AGE_SECONDS = 900


def parse_time(value: Any) -> datetime:
    if not isinstance(value, str):
        raise ValueError("missing timestamp")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("timestamp must include timezone")
    return parsed.astimezone(timezone.utc)


def number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def normalize(payload: Any, now: datetime | None = None) -> dict[str, Any]:
    now = now or datetime.now(timezone.utc)
    if isinstance(payload, dict) and "structuredContent" in payload:
        payload = payload["structuredContent"]
    if isinstance(payload, dict) and "data" in payload:
        payload = payload["data"]
    if not isinstance(payload, dict):
        raise ValueError("expected metric_get data")
    as_of = parse_time(payload.get("asOf"))
    elapsed = (now - as_of).total_seconds()
    if elapsed < 0:
        raise ValueError("export timestamp is in the future")
    selector = payload.get("selector")
    if not isinstance(selector, dict):
        raise ValueError("missing selector")
    symbol, exchange, interval = (selector.get(k) for k in ("symbol", "exchange", "interval"))
    if not all(isinstance(v, str) and 0 < len(v) <= 80 for v in (symbol, exchange, interval)):
        raise ValueError("invalid market selector")
    values = payload.get("values")
    if not isinstance(values, list):
        raise ValueError("missing metric values")
    metrics, rejected = [], []
    seen = set()
    for item in values:
        if not isinstance(item, dict):
            rejected.append("invalid metric")
            continue
        metric = item.get("metric")
        age = item.get("data_age_seconds")
        if not isinstance(metric, str) or metric not in UNITS:
            rejected.append("unsupported metric")
            continue
        if metric in seen:
            rejected.append(metric + ": duplicate")
            continue
        seen.add(metric)
        value = item.get("value")
        if item.get("ok") is not True or not number(value) or not number(age) or age < 0:
            rejected.append(metric + ": unavailable")
            continue
        if item.get("unit") != UNITS[metric]:
            rejected.append(metric + ": unit mismatch")
            continue
        if metric == "rsi" and not 0 <= value <= 100:
            rejected.append(metric + ": out of range")
            continue
        if metric in ("price", "atr", "open_interest", "volume") and value < 0:
            rejected.append(metric + ": out of range")
            continue
        effective_age = elapsed + age
        if effective_age > MAX_AGE_SECONDS:
            rejected.append(metric + ": stale")
            continue
        metrics.append({"metric": metric, "value": value, "unit": item["unit"],
                        "age_seconds": round(effective_age, 1), "params": item.get("params")})
    return {"source": "OpenMarket", "as_of": as_of.isoformat(),
            "selector": {"symbol": symbol, "exchange": exchange, "interval": interval},
            "metrics": metrics, "rejected": rejected,
            "status": "available" if metrics else "unavailable"}


def read_evidence(path: str | Path, now: datetime | None = None) -> dict[str, Any]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return normalize(data, now)


def render_evidence(evidence: dict[str, Any]) -> str:
    selector = evidence["selector"]
    lines = [f"OpenMarket | {selector['symbol']} | {selector['exchange']} | {selector['interval']}",
             f"زمان دریافت: {evidence['as_of']}"]
    labels = {"price": "قیمت", "rsi": "RSI", "atr": "ATR",
              "funding_rate": "نرخ تأمین مالی در ۸ ساعت",
              "open_interest": "بهره باز", "open_interest_delta_pct": "تغییر بهره باز",
              "volume": "حجم"}
    for item in evidence["metrics"]:
        lines.append(f"• {labels[item['metric']]}: {item['value']:,.4f} {item['unit']} "
                     f"(سن داده {item['age_seconds']:.0f} ثانیه)")
    if not evidence["metrics"]:
        lines.append("داده تازه و معتبر در دسترس نیست.")
    if evidence["rejected"]:
        lines.append("برخی شاخص‌ها به دلیل نبود داده معتبر یا تازگی کافی حذف شدند.")
    lines.append("داده مختص همین بازار و بازه است؛ برای تشخیص جریان نهادی کافی نیست.")
    return "\n".join(lines)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Inspect an OpenMarket metric_get export")
    parser.add_argument("path")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        evidence = read_evidence(args.path)
    except (OSError, ValueError, TypeError) as exc:
        parser.exit(2, f"Invalid OpenMarket export: {exc}\n")
    print(json.dumps(evidence, ensure_ascii=False, indent=2) if args.json else render_evidence(evidence))
