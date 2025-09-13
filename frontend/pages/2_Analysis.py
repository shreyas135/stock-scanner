import streamlit as st
import pandas as pd

STOCK_FILE = "stocks.txt"

from common_stock_utils import (
    read_stocks,
    fetch_and_save_stock,
    load_stock_data,
)

# ------------------- Heiken Ashi Helpers -------------------
def get_haiken_ashi_df(df: pd.DataFrame):
    """Calculates the Heikin-Ashi DataFrame from a standard OHLC DataFrame."""
    if df is None or df.empty:
        return pd.DataFrame()

    df = df.copy()
    if "DATE" in df.columns:
        df.set_index("DATE", inplace=True)
    df = df.sort_index()

    df["HA_Close"] = (df["Open"] + df["High"] + df["Low"] + df["Close"]) / 4
    df["HA_Open"] = 0.0
    for i in range(len(df)):
        if i == 0:
            df.loc[df.index[i], "HA_Open"] = df.loc[df.index[i], "Open"]
        else:
            df.loc[df.index[i], "HA_Open"] = (
                (df.loc[df.index[i - 1], "HA_Open"] + df.loc[df.index[i - 1], "HA_Close"]) / 2
            )
    df["HA_High"] = df[["High", "HA_Open", "HA_Close"]].max(axis=1)
    df["HA_Low"] = df[["Low", "HA_Open", "HA_Close"]].min(axis=1)
    df.index.name = "DATE"
    return df


def get_candle_status(df):
    """Checks if the last candle in a DataFrame is green, red, or neutral."""
    if df is None or df.empty:
        return "N/A"
    last_candle = df.iloc[-1]
    if last_candle["Close"] > last_candle["Open"]:
        return "🟢"
    elif last_candle["Close"] < last_candle["Open"]:
        return "🔴"
    else:
        return "⚪"


def get_haiken_ashi_status(df: pd.DataFrame):
    """Checks the status of the last Heikin-Ashi candle."""
    if df is None or df.empty:
        return "N/A"
    last_candle = df.iloc[-1]
    if last_candle["HA_Close"] > last_candle["HA_Open"]:
        return "🟢"
    elif last_candle["HA_Close"] < last_candle["HA_Open"]:
        return "🔴"
    else:
        return "⚪"


def resample_data(df, timeframe: str):
    """Resamples the DataFrame to the specified timeframe."""
    if df is None or df.empty:
        return None
    df = df.copy()
    if "DATE" in df.columns:
        df.set_index("DATE", inplace=True)

    if timeframe == "Daily":
        return df
    elif timeframe == "Weekly":
        return df.resample("W").agg({
            "Open": "first",
            "Close": "last",
            "High": "max",
            "Low": "min",
        }).dropna()
    elif timeframe == "Monthly":
        return df.resample("M").agg({
            "Open": "first",
            "Close": "last",
            "High": "max",
            "Low": "min",
        }).dropna()
    else:
        return None


# ------------------- UI Setup -------------------
st.set_page_config(
    layout="wide",
    page_title="Analysis",
    page_icon="💡"
)

# ================== MAIN APP LAYOUT ==================
query_params = st.query_params
single_stock_symbol = query_params.get("symbol", [None])

if single_stock_symbol:
    symbol_str = single_stock_symbol[0] if isinstance(single_stock_symbol, list) else single_stock_symbol
    if symbol_str:
        stocks_to_analyze = {symbol_str.upper()}
        st.title(f"Analysis for {symbol_str.upper()}")
    else:
        stocks_to_analyze = read_stocks(STOCK_FILE)
        st.title("Stock Analysis")
else:
    stocks_to_analyze = read_stocks(STOCK_FILE)
    st.title("Stock Analysis")

# --- Load and analyze stocks ---
all_stock_data = []

if not stocks_to_analyze:
    st.warning("No stocks found to analyze.")
else:
    status_text = st.empty()
    status_text.info(f"Checking {len(stocks_to_analyze)} stock(s)...")

    for i, symbol in enumerate(sorted(stocks_to_analyze)):
        status_text.info(f"Checking {symbol} ({i+1}/{len(stocks_to_analyze)})...")
        data_df = load_stock_data(symbol)

        if data_df is not None and not data_df.empty:
            monthly_df = resample_data(data_df, "Monthly")
            weekly_df = resample_data(data_df, "Weekly")
            daily_df = resample_data(data_df, "Daily")

            ha_monthly_df = get_haiken_ashi_df(monthly_df)
            ha_weekly_df = get_haiken_ashi_df(weekly_df)
            ha_daily_df = get_haiken_ashi_df(daily_df)

            # ---- Current + past 2 months ----
            def get_last_n_status(df, func, n=3):
                if df is None or df.empty:
                    return ["N/A"] * n
                df = df.tail(n)
                return [func(df.iloc[[-i]]) for i in range(1, n + 1)]

            monthly_status = get_last_n_status(monthly_df, get_candle_status, 3)
            ha_monthly_status = get_last_n_status(ha_monthly_df, get_haiken_ashi_status, 3)

            stock_info = {
                "Stock": symbol,
                "Prev Month (–2)": monthly_status[2],
                "Prev Month (–1)": monthly_status[1],
                "Current Month": monthly_status[0],
                "Weekly": get_candle_status(weekly_df),
                "Daily": get_candle_status(daily_df),
                "HA_Prev Month (–2)": ha_monthly_status[2],
                "HA_Prev Month (–1)": ha_monthly_status[1],
                "HA_Current Month": ha_monthly_status[0],
                "HA_Weekly": get_haiken_ashi_status(ha_weekly_df),
                "HA_Daily": get_haiken_ashi_status(ha_daily_df),
            }
            all_stock_data.append(stock_info)

    status_text.success("Analysis complete!")

# ================== SHOW RESULTS ==================
if all_stock_data:
    df = pd.DataFrame(all_stock_data)

    # -------- Normal Candle Status --------
    st.header("📊 Stock Candle Status")

    all_green_df = df[(df["Daily"] == "🟢") & (df["Weekly"] == "🟢") & (df["Current Month"] == "🟢")]
    all_red_df = df[(df["Daily"] == "🔴") & (df["Weekly"] == "🔴") & (df["Current Month"] == "🔴")]
    mix_df = df.drop(all_green_df.index).drop(all_red_df.index)

    st.markdown("#### ✅ All Green Stocks")
    if not all_green_df.empty:
        st.dataframe(all_green_df[["Stock", "Prev Month (–2)", "Prev Month (–1)", "Current Month", "Weekly", "Daily"]], hide_index=True)
    else:
        st.info("No all-green stocks found.")

    st.markdown("#### ❌ All Red Stocks")
    if not all_red_df.empty:
        st.dataframe(all_red_df[["Stock", "Prev Month (–2)", "Prev Month (–1)", "Current Month", "Weekly", "Daily"]], hide_index=True)
    else:
        st.info("No all-red stocks found.")

    st.markdown("#### ⚖️ Mixed Status Stocks")
    if not mix_df.empty:
        st.dataframe(mix_df[["Stock", "Prev Month (–2)", "Prev Month (–1)", "Current Month", "Weekly", "Daily"]], hide_index=True)
    else:
        st.info("No mixed stocks found.")

    # -------- Heiken Ashi Status --------
    st.header("📊 Heiken Ashi Status")

    ha_all_green_df = df[(df["HA_Daily"] == "🟢") & (df["HA_Weekly"] == "🟢") & (df["HA_Current Month"] == "🟢")]
    ha_all_red_df = df[(df["HA_Daily"] == "🔴") & (df["HA_Weekly"] == "🔴") & (df["HA_Current Month"] == "🔴")]
    ha_mix_df = df.drop(ha_all_green_df.index).drop(ha_all_red_df.index)

    st.markdown("#### ✅ All Green Stocks (Heiken Ashi)")
    if not ha_all_green_df.empty:
        st.dataframe(ha_all_green_df[["Stock", "HA_Prev Month (–2)", "HA_Prev Month (–1)", "HA_Current Month", "HA_Weekly", "HA_Daily"]], hide_index=True)
    else:
        st.info("No all-green stocks found.")

    st.markdown("#### ❌ All Red Stocks (Heiken Ashi)")
    if not ha_all_red_df.empty:
        st.dataframe(ha_all_red_df[["Stock", "HA_Prev Month (–2)", "HA_Prev Month (–1)", "HA_Current Month", "HA_Weekly", "HA_Daily"]], hide_index=True)
    else:
        st.info("No all-red stocks found.")

    st.markdown("#### ⚖️ Mixed Status Stocks (Heiken Ashi)")
    if not ha_mix_df.empty:
        st.dataframe(ha_mix_df[["Stock", "HA_Prev Month (–2)", "HA_Prev Month (–1)", "HA_Current Month", "HA_Weekly", "HA_Daily"]], hide_index=True)
    else:
        st.info("No mixed stocks found.")
