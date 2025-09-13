import pandas as pd
from jugaad_data.nse import stock_df

def fetch_all_stocks_data():
    """Fetches and saves data for all stocks in stocks.txt. Returns a list of status messages."""
    try:
        with open(STOCKS_FILE, "r") as f:
            stocks = [line.strip().upper() for line in f if line.strip()]
    except FileNotFoundError:
        stocks = []
    status_msgs = []
    for symbol in stocks:
        try:
            from_date = ist_today_date() - timedelta(days=365)
            to_date = ist_today_date()
            df = stock_df(symbol=symbol, from_date=from_date, to_date=to_date, series="EQ")
            if df.empty:
                status_msgs.append(f"{symbol}: No data found.")
                continue
            csv_file = os.path.join(DATA_DIR, f"{symbol}.csv")
            df.to_csv(csv_file, index=False)
            status_msgs.append(f"{symbol}: Data refreshed. Rows: {len(df)}")
        except Exception as e:
            status_msgs.append(f"{symbol}: Error - {e}")
    return status_msgs

def fetch_and_save_stock(symbol: str):
    """
    Fetch NSE stock data for the last year and save to a CSV file.
    Returns the DataFrame and a status message.
    """
    try:
        from_date = ist_today_date() - timedelta(days=365)
        to_date = ist_today_date()
        df = stock_df(symbol=symbol, from_date=from_date, to_date=to_date, series="EQ")
        if df.empty:
            return None, f"No data found for {symbol}."
        csv_file = os.path.join(DATA_DIR, f"{symbol}.csv")
        df.to_csv(csv_file, index=False)
        return df, f"Fetched {len(df)} rows. Saved to {csv_file}"
    except Exception as e:
        return None, f"Failed to fetch data: {e}"

def load_stock_data(symbol: str):
    """Loads stock data from the local CSV file."""
    csv_file = os.path.join(DATA_DIR, f"{symbol}.csv")
    if os.path.exists(csv_file):
        df = pd.read_csv(csv_file)
        df["DATE"] = pd.to_datetime(df["DATE"])
        return df
    return None
import os
from datetime import datetime, timedelta

IST_OFFSET = timedelta(hours=5, minutes=30)

def ist_today_date():
    # Return today's date in IST; backend may run in UTC
    now_utc = datetime.utcnow()
    ist = now_utc + IST_OFFSET
    return ist.date()

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data')
STOCKS_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'stocks.txt')

os.makedirs(DATA_DIR, exist_ok=True)
