import os
import argparse
from datetime import date, datetime
from utils import load_config, color_text, make_pretty_date, get_requested_date, get_close_price

def calc_change_percentage(df, ticker_list):
    """
    Calculate the percentage change in close prices for the given DataFrame.
    Args:
        df (DataFrame): DataFrame containing close prices of stock tickers.
        ticker_list (list): List of stock ticker symbols.
    Returns:
        DataFrame: DataFrame with an additional column for percentage change.
    """
    close_filled = df['Close'].ffill()
    change_percentage = (close_filled.pct_change() * 100).round(2)
    for idx in ticker_list:
        df.loc[df.index, ('Change%', idx)] = change_percentage.loc[df.index, idx]
    return df

def fetch_market_data(all_symbols, req_date, fetch_days, include_change=False):
    """
    Fetch market data, calculate percentage changes, and extract records for a target date.

    Args:
        all_symbols (list of str): Flattened list of unique ticker and index symbols.
        req_date (datetime, date, str, or int): The requested target date. Pass -1 for the latest available date.
        fetch_days (int): Number of days to look back for fetching historical market data.
        include_change (bool, optional): Whether to compute and extract 'Change%' columns. Defaults to False.

    Returns:
        tuple: (req_row, pretty_date, df) where:
            - req_row (pd.Series or None): The filtered row rounded to 2 decimals for the target date, or None if unavailable.
            - pretty_date (str or None): Human-readable formatted date string, or None if unavailable.
            - df (pd.DataFrame): The complete historical DataFrame returned from data retrieval.
    """
    selected_columns = [('Close', sym) for sym in all_symbols]
    if include_change:
        selected_columns.extend([('Change%', sym) for sym in all_symbols])

    df = get_close_price(all_symbols, fetch_days)
    if include_change:
        df = calc_change_percentage(df, all_symbols)

    if req_date == -1:
        req_date_str = str(df.index[-1].date())
    elif isinstance(req_date, (datetime, date)):
        req_date_str = f'{req_date:%Y-%m-%d}'
    else:
        req_date_str = str(req_date)

    pretty_date = make_pretty_date(req_date_str)
    try:
        req_row = df.loc[req_date_str, selected_columns].round(2)
        return req_row, pretty_date
    except KeyError:
        print(f"No data available for {req_date_str}")
        return None, None

def print_result_compact(watchlist, req_date, fetch_days):
    """
    Print only the close prices in a minimal, compact format grouped by category.

    Args:
        watchlist (dict of str: list of str): Dictionary categorizing symbols (e.g., {'Stocks': [...], 'Indices': [...]}).
        req_date (datetime, date, str, or int): The requested date for fetching data. Pass -1 for the latest date.
        fetch_days (int): Number of days to look back for fetching data.

    Returns:
        None: Prints the formatted close prices directly to the console.
    """
    all_symbols = list(dict.fromkeys(sum(watchlist.values(), [])))
    
    req_row, pretty_date = fetch_market_data(
        all_symbols, req_date, fetch_days, include_change=False
    )
    if req_row is None:
        return

    print(f'\n{pretty_date}')

    for i, (_, symbols) in enumerate(watchlist.items()):
        if i > 0:
            print()
        for sym in symbols:
            close = req_row[('Close', sym)]
            print(f'{close:.2f}')


def print_result(watchlist, req_date, fetch_days):
    """
    Print a structured, aligned table showing close prices and colored percentage changes categorized by group.

    Args:
        watchlist (dict of str: list of str): Dictionary categorizing symbols (e.g., {'Stocks': [...], 'Indices': [...]}).
        req_date (datetime, date, str, or int): The requested date for fetching data. Pass -1 for the latest date.
        fetch_days (int): Number of days to look back for fetching data.

    Returns:
        None: Prints the formatted result table directly to the console.
    """
    all_symbols = list(dict.fromkeys(sum(watchlist.values(), [])))

    req_row, pretty_date = fetch_market_data(
        all_symbols, req_date, fetch_days, include_change=True
    )
    if req_row is None:
        return

    print(f'\n{pretty_date}')
    print('=' * 45)
    print(f"{'Symbol':<8} {'Close':>12} {'Change %':>12}")

    for _, symbols in watchlist.items():
        print('-' * 45)
        for sym in symbols:
            close = req_row[('Close', sym)]
            change = req_row[('Change%', sym)]

            raw_change_str = f'{change:+.2f}%'
            aligned_change_str = f'{raw_change_str:>12}'
            colored_change_str = color_text(aligned_change_str, change)

            print(f'{sym:<8} {close:>12.2f} {colored_change_str}')

    print('=' * 45)

def main():
    """
    Main function to execute the script.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("-d", "--date", help="Specific date YYYY-MM-DD")
    parser.add_argument("-c", "--compact", action="store_true", help="Compact output")
    args = parser.parse_args()

    config = load_config()

    fetch_days = config.get('FETCH_DAYS')
    tickers = config.get('TICKER_LIST').upper().split(',')
    indices = config.get('INDEX_LIST').upper().split(',')

    watchlist = {
        'Stocks': tickers,
        'Indices': indices
    }

    if args.date:
        req_date = get_requested_date(args.date, fetch_days)
    else:
        req_date = -1 #latest data

    if args.compact:
        print_result_compact(watchlist, req_date, fetch_days)
    else:
        print_result(watchlist, req_date, fetch_days)

if __name__ == '__main__':
    main()