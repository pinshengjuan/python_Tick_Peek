# Tick Peek

A Python script to track and display the closing prices and daily percentage changes of major US and Taiwan stock indices and user-defined stock positions.

## Features

- Fetches closing prices and daily percentage changes for both **US** and **Taiwan (TW)** stocks and major indices (e.g., `^DJI`, `^IXIC`, `^SPX`, `^SOX`, `^VIX`, `^TWII`)
- Supports market-specific filtering (`us`, `tw`, or `all`) via CLI flags
- Independently resolves the latest valid trading day per symbol, preventing `NaN` mismatches across time zones and market holidays
- Automatically repairs trailing `NaN` daily bars caused by post-close settlement delays in `yfinance` using `1m` intraday aggregation with market-session settlement gates
- Loads separated US/TW ticker and index lists from a local `config.json` (templated via `config.example.json`)
- Provides a sectioned compact output mode (`-c`) designed for direct copy-pasting into spreadsheet tables (e.g., Coda)

## Requirements

- Python 3.9+
- `yfinance`
- `numpy`
- `pandas`

Install dependencies with:

```sh
pip install -r requirements.txt
```

## Usage

1. Copy the example configuration file and customize it with your own US and Taiwan stock tickers, indices, and lookback days (`config.json` is ignored by Git to keep your personal watchlist private):
    ```sh
    cp config.example.json config.json
    ```
    Example `config.json` structure:
    ```json
    {
        "TICKER_LIST_US": "AAPL,MSFT,GOOGL",
        "TICKER_LIST_TW": "2330.tw,2454.tw",
        "INDEX_LIST_US": "^DJI,^IXIC,^SPX,^SOX",
        "INDEX_LIST_TW": "^TWII",
        "FETCH_DAYS": 60
    }
    ```

2. Run the script to get the latest closing prices across all configured markets:
    ```sh
    python app.py
    ```

3. Filter by a specific market (`us`, `tw`, or `all`):
    ```sh
    python app.py -m tw
    python app.py -m us
    ```

4. Query a specific historical date in `YYYY-MM-DD` format (must fall within `FETCH_DAYS`):
    ```sh
    python app.py -d 2026-12-14
    ```

5. Use `-c` / `--compact` for sectioned close-price-only output (ideal for copy-pasting into Coda tables):
    ```sh
    python app.py -c
    python app.py -c -m us
    ```

## Output

**Standard Table Mode (`python app.py`):**

```text
==============================================
Symbol            Close     Change %
----------------------------------------------
[TW Stocks]  December 14, 2026
2330.TW         2010.00       +1.26%
2454.TW         3485.00       -0.43%
----------------------------------------------
[TW Indices]  December 14, 2026
^TWII          36814.39       +0.85%
----------------------------------------------
[US Stocks]  December 14, 2026
AAPL             338.65       -0.81%
...
==============================================
```

**Compact Mode (`python app.py -c -m tw`):**

```text
── TW Stocks (December 14, 2026) ──
2010.00
3485.00

── TW Indices (December 14, 2026) ──
36814.39
```

## License

MIT License