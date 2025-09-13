#from jugaad_data.nse import stock_csv

import os
import time
import pandas as pd
import yfinance as yf
from datetime import date, timedelta

def calculate_haiken_ashi(df: pd.DataFrame):
    """
    Calculates the Heiken Ashi OHLC values for a DataFrame.
    Returns a new DataFrame with the HA values.
    """
    if df is None or df.empty:
        return None
    df = df.sort_values(by="Date", ascending=True)
    ha_df = pd.DataFrame(index=df.index)
    ha_df["HA_CLOSE"] = (df["Open"] + df["High"] + df["Low"] + df["Close"]) / 4
    ha_df["HA_OPEN"] = 0.0
    ha_df.iloc[0, ha_df.columns.get_loc("HA_OPEN")] = df["Open"].iloc[0]
    for i in range(1, len(ha_df)):
        prev_ha_open = ha_df.iloc[i - 1]["HA_OPEN"]
        prev_ha_close = ha_df.iloc[i - 1]["HA_CLOSE"]
        ha_df.iloc[i, ha_df.columns.get_loc("HA_OPEN")] = (prev_ha_open + prev_ha_close) / 2
    ha_df["HA_HIGH"] = pd.DataFrame({
        'HA_OPEN': ha_df['HA_OPEN'],
        'HA_CLOSE': ha_df['HA_CLOSE'],
        'HIGH': df['HIGH']
    }).max(axis=1)
    ha_df["HA_LOW"] = pd.DataFrame({
        'HA_OPEN': ha_df['HA_OPEN'],
        'HA_CLOSE': ha_df['HA_CLOSE'],
        'LOW': df['Low']
    }).min(axis=1)
    return ha_df

def get_haiken_ashi_status(df: pd.DataFrame):
    """
    Checks if the last Heiken Ashi candle is green, red, or neutral.
    """
    if df is None or df.empty:
        return "N/A"
    ha_df = calculate_haiken_ashi(df)
    if ha_df is None or ha_df.empty:
        return "N/A"
    last_ha_candle = ha_df.iloc[-1]
    if last_ha_candle["HA_CLOSE"] > last_ha_candle["HA_OPEN"]:
        return "🟢"
    elif last_ha_candle["HA_CLOSE"] < last_ha_candle["HA_OPEN"]:
        return "🔴"
    else:
        return "⚪"

def get_signal(df):
    """
    Calculates a simple buy/sell signal based on recent candles and various patterns.
    Returns a tuple of (signal_type, signal_info).
    """
    if df is None or df.empty:
        return "⚪", "Insufficient data"
    df = df.sort_values(by="DATE", ascending=True)
    # Multi-candle patterns (5+ candles)
    if len(df) >= 5:
        last_five = df.tail(5).reset_index(drop=True)
        c1, c2, c3, c4, c5 = last_five.iloc[0], last_five.iloc[1], last_five.iloc[2], last_five.iloc[3], last_five.iloc[4]
        if (c1["Close"] < c1["Open"] and c2["Close"] < c2["Open"] and c3["Close"] < c3["Open"] and
            c4["Close"] < c4["Open"] and c5["Close"] > c5["Open"] and
            c5["Open"] > c4["Close"] and c5["Close"] > c1["Open"]):
            return "🟢", "Bullish Breakaway"
        if (c1["Close"] > c1["Open"] and c2["Close"] > c2["Open"] and c3["Close"] > c3["Open"] and
            c4["Close"] > c4["Open"] and c5["Close"] < c5["Open"] and
            c5["Open"] < c4["Close"] and c5["Close"] < c1["Open"]):
            return "🔴", "Bearish Breakaway"
    if len(df) >= 3:
        last_three = df.tail(3).reset_index(drop=True)
        c1, c2, c3 = last_three.iloc[0], last_three.iloc[1], last_three.iloc[2]
        if (c1["Close"] > c1["Open"] and c2["Close"] > c2["Open"] and c3["Close"] > c3["Open"] and
            c2["Open"] > c1["Open"] and c3["Open"] > c2["Open"]):
            return "🟢", "Three White Soldiers"
        if (c1["Close"] < c1["Open"] and c2["Close"] < c2["Open"] and c3["Close"] < c3["Open"] and
            c2["Open"] < c1["Open"] and c3["Open"] < c2["Open"]):
            return "🔴", "Three Black Crows"
        if (c1["Close"] < c1["Open"] and abs(c2["Open"] - c2["Close"]) < 0.2 * (c2["High"] - c2["Low"])
            and c3["Close"] > c3["Open"] and c3["Open"] > c1["Close"]):
            return "🟢", "Morning Star"
        if (c1["Close"] < c1["Open"] and abs(c2["Open"] - c2["Close"]) < 0.05 * (c2["High"] - c2["Low"])
            and c3["Close"] > c3["Open"] and c3["Open"] > c1["Close"]):
            return "🟢", "Morning Doji Star"
        if (c1["Close"] > c1["Open"] and abs(c2["Open"] - c2["Close"]) < 0.2 * (c2["High"] - c2["Low"])
            and c3["Close"] < c3["Open"] and c3["Open"] < c1["Close"]):
            return "🔴", "Evening Star"
        if (c1["Close"] > c1["Open"] and abs(c2["Open"] - c2["Close"]) < 0.05 * (c2["High"] - c2["Low"])
            and c3["Close"] < c3["Open"] and c3["Open"] < c1["Close"]):
            return "🔴", "Evening Doji Star"
        if (c1["Close"] > c1["Open"] and c2["Close"] > c2["Open"] and c2["Low"] > c1["High"]
            and c3["Close"] < c3["Open"] and c3["Open"] < c2["Close"] and c3["Close"] > c1["High"]):
            return "🟢", "Bullish Tasuki Gap Up"
        if (c1["Close"] < c1["Open"] and c2["Close"] > c2["Open"] and c2["High"] < c1["High"] and c2["Low"] > c1["Low"]
            and c3["Close"] > c3["Open"] and c3["Close"] > c1["High"]):
            return "🟢", "Three Inside Up"
        if (c1["Close"] > c1["Open"] and c2["Close"] < c2["Open"] and c2["High"] < c1["High"] and c2["Low"] > c1["Low"]
            and c3["Close"] < c3["Open"] and c3["Close"] < c1["Low"]):
            return "🔴", "Three Inside Down"
        if (c1["Close"] < c1["Open"] and c2["Close"] > c2["Open"] and c2["High"] > c1["High"] and c2["Low"] < c1["Low"]
            and c3["Close"] > c3["Open"] and c3["Close"] > c2["Close"]):
            return "🟢", "Three Outside Up"
        if (c1["Close"] > c1["Open"] and c2["Close"] < c2["Open"] and c2["High"] > c1["High"] and c2["Low"] < c1["Low"]
            and c3["Close"] < c3["Open"] and c3["Close"] < c2["Close"]):
            return "🔴", "Three Outside Down"
        if (c1["Close"] < c1["Open"] and c2["Close"] > c2["Open"] and c2["Low"] > c1["Close"] and c2["High"] < c1["Open"]
            and c3["Close"] > c3["Open"] and c3["Low"] > c1["Close"] and c3["High"] < c1["Open"]):
            return "⚪", "Falling Three Methods"
        if (c1["Close"] > c1["Open"] and c2["Close"] < c2["Open"] and c2["High"] < c1["Close"] and c2["Low"] > c1["Open"]
            and c3["Close"] < c3["Open"] and c3["High"] < c1["Close"] and c3["Low"] > c1["Open"]):
            return "⚪", "Rising Three Methods"
    if len(df) >= 2:
        last_two = df.tail(2).reset_index(drop=True)
        c1, c2 = last_two.iloc[0], last_two.iloc[1]
        if (c2["Close"] > c2["Open"] and c1["Close"] < c1["Open"] and c2["Close"] > c1["Open"] and c2["Open"] < c1["Close"]):
            return "🟢", "Bullish Engulfing"
        if (c2["Close"] < c2["Open"] and c1["Close"] > c1["Open"] and c2["Close"] < c1["Open"] and c2["Open"] > c1["Close"]):
            return "🔴", "Bearish Engulfing"
        if (c1["Close"] < c1["Open"] and c2["Close"] > c2["Open"] and c2["Open"] < c1["Close"] and c2["Close"] > (c1["Open"] + c1["Close"]) / 2):
            return "🟢", "Bullish Piercing"
        if (c1["Close"] > c1["Open"] and c2["Close"] < c2["Open"] and c2["Open"] > c1["Close"] and c2["Close"] < (c1["Open"] + c1["Close"]) / 2):
            return "🔴", "Dark Cloud Cover"
        if (c1["Close"] < c1["Open"] and c2["Close"] > c2["Open"] and c2["High"] < c1["High"] and c2["Low"] > c1["Low"]):
            return "🟢", "Bullish Harami"
        if (c1["Close"] > c1["Open"] and c2["Close"] < c2["Open"] and c2["High"] < c1["High"] and c2["Low"] > c1["Low"]):
            return "🔴", "Bearish Harami"
        if (c1["Low"] == c2["Low"] and c1["Close"] < c1["Open"] and c2["Close"] > c2["Open"]):
            return "🟢", "Bullish Tweezer"
        if (c1["High"] == c2["High"] and c1["Close"] > c1["Open"] and c2["Close"] < c2["Open"]):
            return "🔴", "Bearish Tweezer"
    if len(df) >= 1:
        c1 = df.iloc[-1]
        if (c1["Close"] > c1["Open"] and abs(c1["Open"] - c1["Low"]) < 0.01 * (c1["High"] - c1["Low"]) and abs(c1["Close"] - c1["High"]) < 0.01 * (c1["High"] - c1["Low"])):
            return "🟢", "Bullish Marubozu"
        if (c1["Close"] < c1["Open"] and abs(c1["Open"] - c1["High"]) < 0.01 * (c1["High"] - c1["Low"]) and abs(c1["Close"] - c1["Low"]) < 0.01 * (c1["High"] - c1["Low"])):
            return "🔴", "Bearish Marubozu"
        if abs(c1["Open"] - c1["Close"]) < 0.05 * (c1["High"] - c1["Low"]):
            return "⚪", "Doji"
        if (abs(c1["Open"] - c1["Close"]) < 0.05 * (c1["High"] - c1["Low"]) and c1["Low"] < c1["Open"] and (c1["High"] - c1["Open"]) / (c1["High"] - c1["Low"]) < 0.1):
            return "🟢", "Bullish Dragon Fly Doji"
        if (abs(c1["Open"] - c1["Close"]) < 0.05 * (c1["High"] - c1["Low"]) and c1["High"] > c1["Open"] and (c1["Open"] - c1["Low"]) / (c1["High"] - c1["Low"]) < 0.1):
            return "🔴", "Bearish Gravestone Doji"
        if (c1["Close"] > c1["Open"] and (c1["High"] - c1["Low"]) > 3 * abs(c1["Open"] - c1["Close"]) and (c1["Close"] - c1["Low"]) / (0.001 + c1["High"] - c1["Low"]) > 0.6):
            return "🟢", "Hammer"
        if (c1["Close"] > c1["Open"] and (c1["High"] - c1["Low"]) > 3 * abs(c1["Open"] - c1["Close"]) and (c1["High"] - c1["Open"]) / (0.001 + c1["High"] - c1["Low"]) > 0.6):
            return "🟢", "Inverted Hammer"
        if (c1["Open"] > c1["Close"] and (c1["High"] - c1["Low"]) > 3 * abs(c1["Open"] - c1["Close"]) and (c1["Close"] - c1["Low"]) / (0.001 + c1["High"] - c1["Low"]) > 0.6):
            return "🔴", "Hanging Man"
        if (c1["Open"] > c1["Close"] and (c1["High"] - c1["Low"]) > 3 * abs(c1["Open"] - c1["Close"]) and (c1["High"] - c1["Open"]) / (0.001 + c1["High"] - c1["Low"]) > 0.6):
            return "🔴", "Shooting Star"
    return "⚪", "No specific pattern identified"

def get_n_day_signal(df: pd.DataFrame, days: int):
    """
    Analyzes the last 'n' days of data and returns the signal and info.
    """
    if df is None or len(df) < days:
        return "⚪", "Insufficient data"
    df_period = df.sort_values(by="DATE", ascending=True).tail(days)
    return get_signal(df_period)

import os
import pandas as pd
import yfinance as yf
from datetime import date, timedelta

def fetch_and_save_stock(
    symbol: str, 
    data_dir="data-yf", 
    from_date=date(2025, 1, 1), 
    to_date=date(2025, 8, 30)
):
    """
    Fetches stock data for a single symbol using yfinance with an NSE/BSE fallback.
    Saves the data to a CSV file and returns the DataFrame and a status message.
    """
    # Define a list of exchanges to try, with NSE first
    exchanges = [".NS"]
    fetched = False

    os.makedirs(data_dir, exist_ok=True)

    for exchange in exchanges:
        yf_symbol = f"{symbol}{exchange}"

        try:
            df = yf.download(
                yf_symbol,
                start=from_date,
                end=to_date + timedelta(days=1), # Fetch up to and including the 'to_date'
                interval="1d",
                progress=False
            )

            if df is not None and not df.empty:
                df.reset_index(inplace=True)
                csv_file = os.path.join(data_dir, f"{symbol}.csv")
                df.to_csv(csv_file, index=False)
                fetched = True
                return df, f"✅ Fetched {len(df)} rows for {yf_symbol}. Saved to {csv_file}"
            
        except Exception as e:
            # Continue to the next exchange if an error occurs
            pass

    if not fetched:
        return None, f"❌ Failed to fetch data for {symbol} from NSE."

def load_stock_data(symbol: str, data_dir="data-yf"):
    """Loads stock data from the local CSV file."""
    csv_file = os.path.join(data_dir, f"{symbol}.csv")
    if os.path.exists(csv_file):
        df = pd.read_csv(csv_file)
        # Strip whitespace from column names
        df.columns = df.columns.str.strip()
        
        if "Date" in df.columns:
            df["Date"] = pd.to_datetime(df["Date"])
            df.set_index("Date", inplace=True)
            return df
    return None

def read_stocks(stock_file):
    """Reads stock symbols from a text file, one per line."""
    try:
        with open(stock_file, 'r') as f:
            stocks = [line.strip() for line in f if line.strip()]
        return stocks
    except FileNotFoundError:
        print(f"Error: The stock file '{stock_file}' was not found.")
        return []

def fetch_all_stocks_data(
    stock_file="stocks.txt",
    data_dir="data-yf",
    days_back=365,
    debug=True
):
    """
    Fetches and saves data for all stocks by downloading in bulk.
    Handles NSE/BSE fallback and saves data for each stock to a separate CSV.
    """
    stocks = read_stocks(stock_file)
    status_msgs = []
    os.makedirs(data_dir, exist_ok=True)
    
    # Create the full list of tickers with exchanges
    tickers_ns = [f"{s}.NS" for s in stocks]
    
    # Download all stocks from the primary exchange (.NS)
    if debug:
        print(f"[DEBUG] Attempting bulk download for NSE tickers: {tickers_ns}")
    
    # 🗓️ Calculate the dynamic date range
    to_date = date.today()
    from_date = to_date - timedelta(days=days_back)
    
    # The 'group_by' parameter is key for separating data later
    try:
        df_ns = yf.download(
            tickers=tickers_ns,
            start=from_date,
            end=to_date + timedelta(days=1),
            interval="1d",
            progress=False,
            group_by='ticker',
            auto_adjust=True  # 🛠️ Added to prevent the FutureWarning
        )
    except Exception as e:
        status_msgs.append(f"❌ Bulk download failed for NSE: {e}")
        df_ns = pd.DataFrame()
    
    # Process each stock's data
    for symbol in stocks:
        ns_symbol = f"{symbol}.NS"
        
        if (ns_symbol in df_ns.columns.get_level_values(0)) and not df_ns[ns_symbol].empty:
            stock_data = df_ns[ns_symbol]
            stock_data.reset_index(inplace=True)
            csv_file = os.path.join(data_dir, f"{symbol}.csv")
            stock_data.to_csv(csv_file, index=False)
            status_msgs.append(f"✅ {symbol} ({ns_symbol}): Data fetched successfully. Rows: {len(stock_data)}")
        else:
            bo_symbol = f"{symbol}.BO"
            if debug:
                print(f"[DEBUG] No data for {ns_symbol}. Trying fallback to {bo_symbol}.")
            
            try:
                # Single download for the fallback
                df_bo = yf.download(
                    bo_symbol,
                    start=from_date,
                    end=to_date + timedelta(days=1),
                    interval="1d",
                    progress=False,
                    auto_adjust=True # 🛠️ Added to prevent the FutureWarning
                )
                if not df_bo.empty:
                    df_bo.reset_index(inplace=True)
                    csv_file = os.path.join(data_dir, f"{symbol}.csv")
                    df_bo.to_csv(csv_file, index=False)
                    status_msgs.append(f"✅ {symbol} ({bo_symbol}): Data fetched successfully via BSE fallback. Rows: {len(df_bo)}")
                else:
                    status_msgs.append(f"❌ {symbol}: Failed to fetch data from both NSE and BSE.")
            except Exception as e:
                status_msgs.append(f"❌ {symbol}: Failed to fetch data via fallback. Error: {e}")
                
    return status_msgs