# Fastfetch MARKET section

Unicode sparkline MARKET section for fastfetch showing All Ords, S&P 500,
NASDAQ, and ATEC. Backed by a cached yfinance fetch so terminal startup
stays snappy.

Example output:

```
MARKET
All Ords  ▁▂▃▃▄▅▄▅▆▅▆▇▆▇█▇▆▇  8,241  +0.74%
S&P 500   ▂▃▃▅▅▄▆▆▅▇▇▆▇█▇▆▇█  5,892  -1.12%
NASDAQ    ▁▂▃▄▅▄▆▅▆▇▆▇█▇▆▇█▇  18,421  +0.35%
ATEC      ▃▄▅▅▆▅▆▇▅▆▇▆▇█▇▆▇█  12.50  -2.10%
```

## Files

- `market_sparkline.py` — fetches/caches data and prints one formatted line
  per invocation. Cache hit → sub-50ms, no yfinance import.
- `market_section.jsonc` — fastfetch modules fragment to paste into your
  `config.jsonc`.

## Install (Fedora)

```bash
# 1. Python dep
pip install --user yfinance

# 2. Drop the script into your fastfetch config dir
mkdir -p ~/.config/fastfetch
cp market_sparkline.py ~/.config/fastfetch/market_sparkline.py
chmod +x ~/.config/fastfetch/market_sparkline.py

# 3. Warm the cache
python3 ~/.config/fastfetch/market_sparkline.py refresh
```

Paste the contents of `market_section.jsonc` into
`~/.config/fastfetch/config.jsonc`, inside the `modules` array, between your
RESOURCES block and the colour-dots block. Keep logo / SYSTEM / DESKTOP /
RESOURCES / colour dots as they are.

## Background refresh

Append to `~/.bashrc`:

```bash
python3 ~/.config/fastfetch/market_sparkline.py refresh > /dev/null 2>&1 &
```

## Daily cron (6pm AEST)

The cron expression assumes your system timezone is `Australia/Sydney`
(check with `timedatectl | grep -i zone`). If not, convert accordingly.

```bash
crontab -e
# add:
0 18 * * * /usr/bin/python3 $HOME/.config/fastfetch/market_sparkline.py refresh >/dev/null 2>&1
```

## CLI

```
market_sparkline.py allords   # or sp500 / nasdaq / atec
market_sparkline.py refresh   # silent; updates cache for all tickers
```

## Behaviour

- Single batched `yf.download` over 5y daily closes, then resampled to
  monthly for the sparkline; last two daily closes give the daily return
  (naturally handles weekends / closed markets).
- Cache: `~/.config/fastfetch/chart_cache.json`, 24h TTL, all four tickers
  stored together under one timestamp. Atomic write via temp + rename.
- On a cache hit, `yfinance` is never imported.
- Fetch failure falls back to stale cache; with no cache and no network,
  exits silently with no stdout. Errors go only to stderr.
