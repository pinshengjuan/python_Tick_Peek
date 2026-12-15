import sys
import json
from datetime import datetime, time, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo
import pandas as pd
import yfinance as yf

_NY_TZ = ZoneInfo("America/New_York")
_TW_TZ = ZoneInfo("Asia/Taipei")
_SESSION_SETTLED_ET = time(16, 15)
_SESSION_SETTLED_TW = time(13, 45)


def load_config(config_name: str = "config.json") -> dict[str, Any]:
    """
    Load configuration from a JSON file.
    Falls back to hardcoded defaults if the file is missing or invalid.
    """
    default_config = {
        'TICKER_LIST_US': ['GOOGL'],
        'TICKER_LIST_TW': ['2330.tw'],
        'INDEX_LIST_US': ['^DJI'],
        'INDEX_LIST_TW': ['^TWII'],
        'FETCH_DAYS': 60,
    }

    config_path = Path(__file__).parent / config_name

    if not config_path.exists():
        print(
            f"Warning: {config_name} not found. "
            f"Copy 'config.example.json' to '{config_name}' to customize your tickers. "
            "Falling back to defaults."
        )
        return default_config

    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            user_config = json.load(f)
            final_config = {**default_config, **user_config}
            return final_config

    except json.JSONDecodeError as e:
        print(f"Error: Failed to parse {config_name}. Invalid JSON format: {e}")
        return default_config
    except Exception as e:
        print(f"Unexpected error loading config: {e}")
        return default_config


def make_pretty_date(date_str: str) -> str:
    """
    Convert a date string from YYYY-MM-DD format to a more human-readable format.
    """
    date_obj = datetime.strptime(date_str, '%Y-%m-%d')
    return date_obj.strftime('%B %d, %Y')


def color_text(text: str, number: float) -> str:
    """
    Color the text based on the number's value.
    """
    if number > 0:
        return f"\033[92m{text:>10}\033[0m"  # Green
    elif number < 0:
        return f"\033[91m{text:>10}\033[0m"  # Red
    else:
        return f"{text:>10}"


def get_requested_date(arg_req_date, fetch_days):
    """
    Validate and convert the requested date string to a datetime object.
    """
    req_date = datetime.strptime(arg_req_date, "%Y-%m-%d")
    now = datetime.now()
    start = now - timedelta(days=fetch_days)
    if req_date < start or req_date > now:
        print(f"Request date {req_date} is out of range.")
        sys.exit()
    return req_date


def _is_market_settled(ticker: str, last_date) -> bool:
    """
    Verify whether the target market session has settled for the given date
    to prevent look-ahead bias from partial intraday 1m bars.
    """
    if ticker.endswith((".TW", ".TWO")):
        tz = _TW_TZ
        settled_time = _SESSION_SETTLED_TW
    else:
        tz = _NY_TZ
        settled_time = _SESSION_SETTLED_ET

    now_local = datetime.now(tz)
    if last_date < now_local.date():
        return True
    if last_date == now_local.date() and now_local.time() >= settled_time:
        return True
    return False


def _repair_latest_nan_bar(df: pd.DataFrame, tickers: list[str]) -> pd.DataFrame:
    """
    Repair trailing NaN daily placeholder bars caused by post-close settlement delays
    in yfinance by aggregating 1m intraday bars when the market session has closed.
    """
    if df.empty:
        return df

    last_idx = df.index[-1]
    last_date = last_idx.date()
    start_date = last_date.strftime("%Y-%m-%d")
    end_date = (last_date + timedelta(days=1)).strftime("%Y-%m-%d")

    for ticker in tickers:
        if ('Close', ticker) not in df.columns:
            continue
        if not pd.isna(df.loc[last_idx, ('Close', ticker)]):
            continue

        if not _is_market_settled(ticker, last_date):
            continue

        try:
            stock = yf.Ticker(ticker)
            df_1m = stock.history(
                start=start_date,
                end=end_date,
                interval="1m",
                auto_adjust=True
            )
        except Exception:
            continue

        if df_1m.empty:
            continue

        df_1m = df_1m.dropna(subset=["Open", "High", "Low", "Close"])
        if df_1m.empty:
            continue

        df_1m = df_1m.sort_index()

        ohlcv_map = {
            "Open": df_1m["Open"].iloc[0],
            "High": df_1m["High"].max(),
            "Low": df_1m["Low"].min(),
            "Close": df_1m["Close"].iloc[-1],
            "Volume": df_1m["Volume"].sum(),
        }
        for col, val in ohlcv_map.items():
            if (col, ticker) in df.columns:
                df.loc[last_idx, (col, ticker)] = val

    return df


def get_close_price(tickers: list[str], fetch_days: int) -> pd.DataFrame:
    """
    Fetch the close prices of the specified stock tickers and repair trailing NaN bars.
    """
    end_date = datetime.now()
    start_date = end_date - timedelta(days=fetch_days)
    stock = yf.Tickers(tickers)
    df = stock.history(start=start_date, end=end_date, progress=False)
    df = _repair_latest_nan_bar(df, tickers)
    return df