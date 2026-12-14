import argparse
from datetime import date, datetime
import pandas as pd
from utils import load_config, color_text, make_pretty_date, get_requested_date, get_close_price


def calc_change_percentage(df, ticker_list):
    """
    Calculate the percentage change in close prices for the given DataFrame.
    """
    close_filled = df['Close'].ffill()
    change_percentage = (close_filled.pct_change() * 100).round(2)
    for idx in ticker_list:
        df.loc[df.index, ('Change%', idx)] = change_percentage.loc[df.index, idx]
    return df


def fetch_latest_per_symbol(all_symbols, fetch_days, include_change=False):
    """
    Fetch the latest valid non-NaN record independently for each symbol.
    Solves timezone and holiday mismatches between US and TW markets.
    """
    df = get_close_price(all_symbols, fetch_days)
    if include_change:
        df = calc_change_percentage(df, all_symbols)

    latest_data = {}
    latest_dates = {}

    for sym in all_symbols:
        valid_series = df[('Close', sym)].dropna()
        if valid_series.empty:
            latest_data[('Close', sym)] = float('nan')
            if include_change:
                latest_data[('Change%', sym)] = float('nan')
            latest_dates[sym] = "N/A"
            continue

        last_idx = valid_series.index[-1]
        latest_data[('Close', sym)] = round(float(valid_series.iloc[-1]), 2)
        latest_dates[sym] = make_pretty_date(str(last_idx.date()))

        if include_change:
            chg_val = df.loc[last_idx, ('Change%', sym)]
            latest_data[('Change%', sym)] = round(float(chg_val), 2) if pd.notna(chg_val) else 0.0

    return latest_data, latest_dates


def fetch_specific_date(all_symbols, req_date, fetch_days, include_change=False):
    """
    Fetch market data for a specific historical date.
    """
    selected_columns = [('Close', sym) for sym in all_symbols]
    if include_change:
        selected_columns.extend([('Change%', sym) for sym in all_symbols])

    df = get_close_price(all_symbols, fetch_days)
    if include_change:
        df = calc_change_percentage(df, all_symbols)

    if isinstance(req_date, (datetime, date)):
        req_date_str = f'{req_date:%Y-%m-%d}'
    else:
        req_date_str = str(req_date)

    pretty_date = make_pretty_date(req_date_str)
    try:
        req_row = df.loc[req_date_str, selected_columns].round(2)
        data_dict = req_row.to_dict()
        dates_dict = {sym: pretty_date for sym in all_symbols}
        return data_dict, dates_dict
    except KeyError:
        print(f"No data available for {req_date_str}")
        return None, None


def get_market_snapshot(all_symbols, req_date, fetch_days, include_change=False):
    """
    Unified entry point to retrieve either the latest valid close or a specific date's close.
    """
    if req_date == -1:
        return fetch_latest_per_symbol(all_symbols, fetch_days, include_change)
    return fetch_specific_date(all_symbols, req_date, fetch_days, include_change)


def print_result_compact(watchlist, req_date, fetch_days):
    """
    Print close prices in a clean, minimal format grouped by category for easy Coda copy-pasting.
    """
    all_symbols = list(dict.fromkeys(sum(watchlist.values(), [])))
    if not all_symbols:
        print("No symbols configured for the selected market.")
        return

    data_dict, dates_dict = get_market_snapshot(
        all_symbols, req_date, fetch_days, include_change=False
    )
    if data_dict is None:
        return

    print()
    for i, (category, symbols) in enumerate(watchlist.items()):
        if not symbols:
            continue
        if i > 0:
            print()

        # Display the actual trading date of the first symbol in this group
        group_date = dates_dict.get(symbols[0], "")
        print(f'── {category} ({group_date}) ──')

        for sym in symbols:
            close = data_dict[('Close', sym)]
            if pd.isna(close):
                print('N/A')
            else:
                print(f'{close:.2f}')
    print()


def print_result(watchlist, req_date, fetch_days):
    """
    Print a structured, aligned table showing close prices and colored percentage changes.
    """
    all_symbols = list(dict.fromkeys(sum(watchlist.values(), [])))
    if not all_symbols:
        print("No symbols configured for the selected market.")
        return

    data_dict, dates_dict = get_market_snapshot(
        all_symbols, req_date, fetch_days, include_change=True
    )
    if data_dict is None:
        return

    print()
    print('=' * 46)
    print(f"{'Symbol':<10} {'Close':>12} {'Change %':>12}")

    for category, symbols in watchlist.items():
        if not symbols:
            continue
        group_date = dates_dict.get(symbols[0], "")
        print('-' * 46)
        print(f'[{category}]  {group_date}')
        for sym in symbols:
            close = data_dict[('Close', sym)]
            change = data_dict[('Change%', sym)]

            if pd.isna(close):
                print(f'{sym:<10} {"N/A":>12} {"N/A":>12}')
                continue

            raw_change_str = f'{change:+.2f}%'
            aligned_change_str = f'{raw_change_str:>12}'
            colored_change_str = color_text(aligned_change_str, change)

            print(f'{sym:<10} {close:>12.2f} {colored_change_str}')

    print('=' * 46)


def parse_symbols(raw_str):
    """
    Split comma-separated symbol strings cleanly.
    """
    if not raw_str:
        return []
    return [s.strip().upper() for s in raw_str.split(',') if s.strip()]


def main():
    parser = argparse.ArgumentParser(description="Fetch stock and index close prices.")
    parser.add_argument("-d", "--date", help="Specific date YYYY-MM-DD")
    parser.add_argument("-c", "--compact", action="store_true", help="Compact output for Coda paste")
    parser.add_argument(
        "-m", "--market",
        type=str.lower,
        choices=["us", "tw", "all"],
        default="all",
        help="Target market to display: 'us', 'tw', or 'all' (default: all)"
    )
    args = parser.parse_args()

    config = load_config()
    fetch_days = config.get('FETCH_DAYS')

    watchlist = {}
    # Order matches Coda layout: Left (TW) -> Right (US)
    if args.market in ("tw", "all"):
        watchlist['TW Stocks'] = parse_symbols(config.get('TICKER_LIST_TW'))
        watchlist['TW Indices'] = parse_symbols(config.get('INDEX_LIST_TW'))

    if args.market in ("us", "all"):
        watchlist['US Stocks'] = parse_symbols(config.get('TICKER_LIST_US'))
        watchlist['US Indices'] = parse_symbols(config.get('INDEX_LIST_US'))

    if args.date:
        req_date = get_requested_date(args.date, fetch_days)
    else:
        req_date = -1

    if args.compact:
        print_result_compact(watchlist, req_date, fetch_days)
    else:
        print_result(watchlist, req_date, fetch_days)


if __name__ == '__main__':
    main()