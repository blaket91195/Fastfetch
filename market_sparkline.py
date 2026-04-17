#!/usr/bin/env python3
"""Fastfetch MARKET module: per-ticker sparkline + price + daily %.

Usage:
    market_sparkline.py <allords|sp500|nasdaq|atec|refresh>

A cache hit avoids importing yfinance, so fastfetch stays fast.
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

TICKERS = {
    "allords": "^AORD",
    "sp500": "^GSPC",
    "nasdaq": "^IXIC",
    "atec": "ATEC.AX",
}
CACHE = Path.home() / ".config" / "fastfetch" / "chart_cache.json"
TTL = 24 * 60 * 60
BLOCKS = "\u2581\u2582\u2583\u2584\u2585\u2586\u2587\u2588"
WIDTH = 18
GREEN = "\033[32m"
RED = "\033[31m"
RESET = "\033[0m"


def load_cache():
    try:
        with CACHE.open("r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return None


def save_cache(payload):
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    tmp = CACHE.with_suffix(CACHE.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(payload, f)
    os.replace(tmp, CACHE)


def is_fresh(cache):
    return (time.time() - cache.get("timestamp", 0)) < TTL


def fetch_all():
    import yfinance as yf

    symbols = list(TICKERS.values())
    df = yf.download(
        symbols,
        period="5y",
        interval="1d",
        auto_adjust=True,
        progress=False,
        group_by="ticker",
        threads=True,
    )
    data = {}
    for key, sym in TICKERS.items():
        try:
            closes = df[sym]["Close"].dropna()
            if len(closes) < 2:
                continue
            monthly = closes.resample("ME").last().dropna().tail(60).tolist()
            data[key] = {
                "monthly": [float(v) for v in monthly],
                "current": float(closes.iloc[-1]),
                "prev": float(closes.iloc[-2]),
            }
        except Exception as e:
            print(f"{sym}: {e}", file=sys.stderr)
    return data


def build_payload():
    return {"timestamp": time.time(), "data": fetch_all()}


def downsample(vals, n):
    if len(vals) <= n:
        return list(vals)
    return [vals[i * (len(vals) - 1) // (n - 1)] for i in range(n)]


def sparkline(vals):
    if not vals:
        return ""
    lo, hi = min(vals), max(vals)
    if hi == lo:
        return BLOCKS[0] * len(vals)
    span = hi - lo
    return "".join(BLOCKS[round((v - lo) / span * 7)] for v in vals)


def format_price(p):
    return f"{p:,.0f}" if p >= 1000 else f"{p:,.2f}"


def format_change(cur, prev):
    pct = (cur - prev) / prev * 100
    if pct >= 0:
        return f"{GREEN}+{pct:.2f}%{RESET}"
    return f"{RED}{pct:.2f}%{RESET}"


def render(entry):
    spark = sparkline(downsample(entry["monthly"], WIDTH))
    return f"{spark}  {format_price(entry['current'])}  {format_change(entry['current'], entry['prev'])}"


def main():
    if len(sys.argv) < 2:
        return
    arg = sys.argv[1]

    if arg == "refresh":
        try:
            save_cache(build_payload())
        except Exception as e:
            print(e, file=sys.stderr)
        return

    if arg not in TICKERS:
        return

    cache = load_cache()
    if cache and is_fresh(cache) and arg in cache.get("data", {}):
        print(render(cache["data"][arg]))
        return

    try:
        payload = build_payload()
        save_cache(payload)
        cache = payload
    except Exception as e:
        print(e, file=sys.stderr)

    if cache and arg in cache.get("data", {}):
        print(render(cache["data"][arg]))


if __name__ == "__main__":
    main()
