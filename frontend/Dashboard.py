import streamlit as st
import pandas as pd
import os
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np
from common_stock_utils import fetch_and_save_stock, read_stocks, load_stock_data

# ------------------- Config -------------------
STOCK_FILE = "stocks.txt"
DATA_DIR = "data"
os.makedirs(DATA_DIR, exist_ok=True)

def calculate_indicators(df: pd.DataFrame):    
    # Ensure numeric types
    for col in ["Open", "High", "Low", "Close", "Volume"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    
    # Drop rows with missing values after conversion
    df = df.dropna(subset=["Close"])
    
    # EMA
    df["EMA_50"] = df["Close"].ewm(span=50, adjust=False).mean()
    df["EMA_200"] = df["Close"].ewm(span=200, adjust=False).mean()
    
    # RSI
    delta = df["Close"].diff()
    gain = (delta.where(delta > 0, 0)).rolling(14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
    rs = gain / loss
    df["RSI"] = 100 - (100 / (1 + rs))
    
    # MACD
    df["EMA_12"] = df["Close"].ewm(span=12, adjust=False).mean()
    df["EMA_26"] = df["Close"].ewm(span=26, adjust=False).mean()
    df["MACD"] = df["EMA_12"] - df["EMA_26"]
    df["Signal"] = df["MACD"].ewm(span=9, adjust=False).mean()
    df["MACD_Hist"] = df["MACD"] - df["Signal"]
    
    # Bollinger Bands
    period = 20
    df["SMA_20"] = df["Close"].rolling(window=period).mean()
    df["STD_DEV"] = df["Close"].rolling(window=period).std()
    df["BB_Upper"] = df["SMA_20"] + (df["STD_DEV"] * 2)
    df["BB_Lower"] = df["SMA_20"] - (df["STD_DEV"] * 2)
    
    # Stochastic Oscillator
    df['14-low'] = df['Low'].rolling(14).min()
    df['14-high'] = df['High'].rolling(14).max()
    df['%K'] = (df['Close'] - df['14-low']) * 100 / (df['14-high'] - df['14-low'])
    df['%D'] = df['%K'].rolling(3).mean()
    
    return df

def calculate_signals(df):
    df["Signal_Type"] = None
    df["Signal_Info"] = None
    for i, row in df.iterrows():
        # Buy Signal Logic
        if (
            row["EMA_50"] > row["EMA_200"] 
            and row["MACD"] > row["Signal"]
            and row["RSI"] > 30 and row["RSI"] < 70
            and row["Close"] < row["SMA_20"]
        ):
            df.loc[i, "Signal_Type"] = "BUY"
            df.loc[i, "Signal_Info"] = "Uptrend (EMA 50>200) + Bullish MACD + Price Pullback to SMA_20"
        # Sell Signal Logic
        elif (
            row["EMA_50"] < row["EMA_200"]
            and row["MACD"] < row["Signal"]
            and row["RSI"] > 30 and row["RSI"] < 70
            and row["Close"] > row["SMA_20"]
        ):
            df.loc[i, "Signal_Type"] = "SELL"
            df.loc[i, "Signal_Info"] = "Downtrend (EMA 50<200) + Bearish MACD + Price Rally to SMA_20"
    return df

def calculate_heikin_ashi(df):
    df_heikin = df.copy()
    df_heikin['HA_Close'] = (df_heikin['Open'] + df_heikin['High'] + df_heikin['Low'] + df_heikin['Close']) / 4
    df_heikin['HA_Open'] = 0.0
    for i in range(len(df_heikin)):
        if i == 0:
            df_heikin.loc[df_heikin.index[i], 'HA_Open'] = df_heikin.loc[df_heikin.index[i], 'Open']
        else:
            df_heikin.loc[df_heikin.index[i], 'HA_Open'] = (df_heikin.loc[df_heikin.index[i-1], 'HA_Open'] + df_heikin.loc[df_heikin.index[i-1], 'HA_Close']) / 2
    df_heikin['HA_High'] = df_heikin[['High', 'HA_Open', 'HA_Close']].max(axis=1)
    df_heikin['HA_Low'] = df_heikin[['Low', 'HA_Open', 'HA_Close']].min(axis=1)
    return df_heikin

def create_chart_figure(df_chart, df_heikin, session_state):
    rows = 1
    row_heights = [0.5]
    titles = [f"Price Chart"]
    
    if session_state.show_volume:
        rows += 1
        row_heights.append(0.1)
        titles.append("Volume")
    if session_state.show_rsi:
        rows += 1
        row_heights.append(0.15)
        titles.append("RSI")
    if session_state.show_macd:
        rows += 1
        row_heights.append(0.15)
        titles.append("MACD")
    if session_state.show_stoch:
        rows += 1
        row_heights.append(0.15)
        titles.append("Stochastic Oscillator")
    
    fig = make_subplots(
        rows=rows, cols=1, shared_xaxes=True,
        row_heights=row_heights,
        vertical_spacing=0.05,
        subplot_titles=titles
    )

    candlestick_colors = { 'increasing': "green", 'decreasing': 'red' }
    
    # Plot the main chart type
    if session_state.chart_type == "Candlestick":
        fig.add_trace(go.Candlestick(
            x=df_chart['Date'], open=df_chart['Open'], high=df_chart['High'],
            low=df_chart['Low'], close=df_chart['Close'], name="Price",
            increasing_line_color=candlestick_colors['increasing'],
            decreasing_line_color=candlestick_colors['decreasing'],
            increasing_fillcolor="green",
            decreasing_fillcolor="red"
        ), row=1, col=1)
    else: # Heikin-Ashi
        fig.add_trace(go.Candlestick(
            x=df_heikin['Date'], open=df_heikin['HA_Open'], high=df_heikin['HA_High'],
            low=df_heikin['HA_Low'], close=df_heikin['HA_Close'], name="Heikin-Ashi",
            increasing_line_color=candlestick_colors['increasing'],
            decreasing_line_color=candlestick_colors['decreasing']
        ), row=1, col=1)

    # Plot optional indicators on the main chart with thicker lines
    if session_state.show_ema_50:
        fig.add_trace(go.Scatter(x=df_chart['Date'], y=df_chart['EMA_50'], line=dict(color='blue', width=2), name="EMA 50"), row=1, col=1)
    if session_state.show_ema_200:
        fig.add_trace(go.Scatter(x=df_chart['Date'], y=df_chart['EMA_200'], line=dict(color='orange', width=2), name="EMA 200"), row=1, col=1)
    if session_state.show_bb:
        fig.add_trace(go.Scatter(x=df_chart['Date'], y=df_chart['BB_Upper'], line=dict(color='lightgrey', width=1, dash='dash'), name="Upper BB", legendgroup='bb'), row=1, col=1)
        fig.add_trace(go.Scatter(x=df_chart['Date'], y=df_chart['BB_Lower'], line=dict(color='lightgrey', width=1, dash='dash'), name="Lower BB", legendgroup='bb', fill='tonexty', fillcolor='rgba(128,128,128,0.1)'), row=1, col=1)
        fig.add_trace(go.Scatter(x=df_chart['Date'], y=df_chart['SMA_20'], line=dict(color='purple', width=2, dash='dash'), name="SMA 20"), row=1, col=1)

    # Plot buy/sell signals with larger markers
    if session_state.show_signals:
        buy_signals = df_chart[df_chart["Signal_Type"] == "BUY"]
        sell_signals = df_chart[df_chart["Signal_Type"] == "SELL"]
        fig.add_trace(go.Scatter(
            x=buy_signals["Date"], y=buy_signals["Low"], mode="markers",
            marker_symbol="triangle-up", marker_color="green", marker_size=15,
            name="BUY Signal"
        ), row=1, col=1)
        fig.add_trace(go.Scatter(
            x=sell_signals["Date"], y=sell_signals["High"], mode="markers",
            marker_symbol="triangle-down", marker_color="red", marker_size=15,
            name="SELL Signal"
        ), row=1, col=1)

    # Plot optional sub-charts with refined colors
    current_row = 2
    if session_state.show_volume:
        fig.add_trace(go.Bar(x=df_chart["Date"], y=df_chart["Volume"], marker_color=["green" if c >= o else "red" for o, c in zip(df_chart["Open"], df_chart["Close"])], name="Volume", opacity=0.7), row=current_row, col=1)
        current_row += 1
    
    if session_state.show_rsi:
        fig.add_trace(go.Scatter(x=df_chart['Date'], y=df_chart['RSI'], line=dict(color='gold', width=2), name="RSI"), row=current_row, col=1)
        fig.add_hline(y=70, line_dash="dash", line_color="red", row=current_row, col=1)
        fig.add_hline(y=30, line_dash="dash", line_color="green", row=current_row, col=1)
        current_row += 1
    
    if session_state.show_macd:
        fig.add_trace(go.Scatter(x=df_chart['Date'], y=df_chart['MACD'], line=dict(color='cyan', width=2), name="MACD"), row=current_row, col=1)
        fig.add_trace(go.Scatter(x=df_chart['Date'], y=df_chart['Signal'], line=dict(color='yellow', width=2), name="Signal"), row=current_row, col=1)
        fig.add_trace(go.Bar(x=df_chart['Date'], y=df_chart['MACD_Hist'], marker_color=["green" if c >= 0 else "red" for c in df_chart['MACD_Hist']], name="MACD Histogram", opacity=0.8), row=current_row, col=1)
        current_row += 1

    if session_state.show_stoch:
        fig.add_trace(go.Scatter(x=df_chart['Date'], y=df_chart['%K'], line=dict(color='lime', width=2), name="%K"), row=current_row, col=1)
        fig.add_trace(go.Scatter(x=df_chart['Date'], y=df_chart['%D'], line=dict(color='magenta', width=2), name="%D"), row=current_row, col=1)
        fig.add_hline(y=80, line_dash="dash", line_color="red", row=current_row, col=1)
        fig.add_hline(y=20, line_dash="dash", line_color="green", row=current_row, col=1)
        current_row += 1
        
    fig.update_layout(
        title="", 
        xaxis_rangeslider_visible=False,
        hovermode="x unified", 
        template="plotly_dark",
        height=500 + (rows - 1) * 100,
        hoverlabel=dict(namelength=-1)
    )
    
    fig.update_yaxes(hoverformat=".2f")
    return fig

# ------------------- Session State -------------------
if "stocks" not in st.session_state:
    st.session_state.stocks = sorted(list(read_stocks(STOCK_FILE)))
if "new_stock_input" not in st.session_state:
    st.session_state.new_stock_input = ""
if "chart_symbol" not in st.session_state:
    st.session_state.chart_symbol = st.session_state.stocks[0] if st.session_state.stocks else None
if "chart_type" not in st.session_state:
    st.session_state.chart_type = "Heikin-Ashi"
if "show_volume" not in st.session_state:
    st.session_state.show_volume = True
if "show_ema_50" not in st.session_state:
    st.session_state.show_ema_50 = False
if "show_ema_200" not in st.session_state:
    st.session_state.show_ema_200 = False
if "show_bb" not in st.session_state:
    st.session_state.show_bb = False
if "show_rsi" not in st.session_state:
    st.session_state.show_rsi = False
if "show_macd" not in st.session_state:
    st.session_state.show_macd = False
if "show_stoch" not in st.session_state:
    st.session_state.show_stoch = False
if "show_signals" not in st.session_state:
    st.session_state.show_signals = True

# ------------------- UI Setup -------------------
st.set_page_config(layout="wide", page_title="Dashboard", page_icon="📈")
st.markdown(
    """
    <style>
    .streamlit-expanderHeader { font-size: 1.25rem; font-weight: 600; }
    h1 { margin-top: 0px; font-size: 32px; }
    .main-header { text-align: center; margin-bottom: 20px; }
    </style>
    """,
    unsafe_allow_html=True
)

if st.session_state.chart_symbol:
    st.markdown(f"<h1 class='main-header'>NSE - {st.session_state.chart_symbol}</h1>", unsafe_allow_html=True)
else:
    st.title("Indian Stock Market Analysis Dashboard")

with st.sidebar:
    st.header("App Controls")
    
    def add_new_stock():
        new_stock = st.session_state.new_stock_input.upper().strip()
        if new_stock:
            stocks_set = read_stocks(STOCK_FILE)
            if new_stock not in stocks_set:
                with open(STOCK_FILE, "a") as f:
                    f.write(new_stock + "\n")
                st.session_state.stocks = sorted(list(read_stocks(STOCK_FILE)))
                st.session_state.new_stock_input = ""
                st.session_state.chart_symbol = new_stock
                st.rerun()

    st.text_input("Enter Stock Symbol (e.g. TCS, RELIANCE)", key="new_stock_input", on_change=add_new_stock)
    
    # Ensure chart_symbol is always valid
    if st.session_state.stocks:
        if st.session_state.chart_symbol not in st.session_state.stocks:
            st.session_state.chart_symbol = st.session_state.stocks[0]
    else:
        st.session_state.chart_symbol = None

    selected_symbol = st.selectbox("Select Stock Symbol", options=st.session_state.stocks, key="chart_symbol")

    st.subheader("Timeframe")
    timeframe = st.selectbox(
    "Select Timeframe", 
    ["Daily", "Weekly", "Monthly"], 
    index=2,
    key="chart_timeframe"
)
    recommendations_url = f"/Analysis?symbol={selected_symbol}"
    st.markdown(f'<a href="{recommendations_url}" target="_blank" style="text-decoration:none;font-weight:600;">🔗 Recommendations for {selected_symbol}</a>', unsafe_allow_html=True)

    with st.expander("Chart & Indicator Controls"):
        st.radio("Select Chart Type", ["Candlestick", "Heikin-Ashi"], key="chart_type")
        st.subheader("Indicators")
        st.checkbox("Show Volume", value=True, key="show_volume")
        st.checkbox("Show Buy/Sell Signals", value=True, key="show_signals")
        st.checkbox("Show EMA 50", value=False, key="show_ema_50")
        st.checkbox("Show EMA 200", value=False, key="show_ema_200")
        st.checkbox("Show Bollinger Bands", value=False, key="show_bb")
        st.checkbox("Show RSI", value=False, key="show_rsi")
        st.checkbox("Show MACD", value=False, key="show_macd")
        st.checkbox("Show Stochastic", value=False, key="show_stoch")

# ------------------- Data Load & Processing -------------------
if not selected_symbol:
    st.warning("No stocks found. Please add a stock using the sidebar.")
    st.stop()

data_df = load_stock_data(selected_symbol)
if data_df is None or data_df.empty:
    with st.spinner(f"Downloading data for {selected_symbol}..."):
        df, msg = fetch_and_save_stock(selected_symbol) 
    if df is None:
        st.error(msg)
        st.stop()
    data_df = df
    st.rerun()


# --- Process Data for Charting ---
df_chart = data_df.copy()
df_chart.index.name = "Date"
df_chart = df_chart.sort_index()

# Calculate Heikin-Ashi and standard indicators first on daily data
df_chart = calculate_indicators(df_chart)
df_chart = calculate_signals(df_chart)

df_heikin = None  # Will be set after resampling for weekly/monthly

# --- Filter and Aggregate Data Based on Timeframe ---
if st.session_state.chart_timeframe == "Weekly":
    # Step 1: Resample original OHLC to weekly timeframe first
    df_weekly = data_df.resample("W").agg({
        "Open": "first",
        "High": "max",
        "Low": "min",
        "Close": "last",
        "Volume": "sum"
    }).dropna()

    # Step 2: Calculate indicators on the weekly OHLC data
    df_chart = calculate_indicators(df_weekly.copy())
    df_chart = calculate_signals(df_chart)

    # Step 3: Now calculate Heikin-Ashi on the weekly data
    df_heikin = calculate_heikin_ashi(df_weekly.copy())

    # Step 4: Align with the first trading day of the week for plotting
    week_first_dates = (
        data_df.groupby(data_df.index.to_period("W"))
        .apply(lambda x: x.index.min())
    )
    week_first_dates = week_first_dates.reindex(df_weekly.index.to_period("W"))
    
    # Safely assign the first date index
    df_chart.index = week_first_dates.values
    df_heikin.index = week_first_dates.values

    # Step 5: Reset for plotting
    df_chart = df_chart.reset_index().rename(columns={"index": "Date"})
    df_heikin = df_heikin.reset_index().rename(columns={"index": "Date"})
elif st.session_state.chart_timeframe == "Monthly":
    # Step 1: Resample original OHLC to monthly timeframe first
    df_monthly = data_df.resample("M").agg({
        "Open": "first", 
        "High": "max", 
        "Low": "min", 
        "Close": "last", 
        "Volume": "sum"
    }).dropna()

    # Step 2: Calculate all indicators on the monthly OHLC data
    df_chart = calculate_indicators(df_monthly.copy())
    df_chart = calculate_signals(df_chart)

    # Step 3: Now calculate Heikin-Ashi on the monthly data
    df_heikin = calculate_heikin_ashi(df_monthly.copy())

    # Step 4: Align with actual trading dates
    month_first_dates = (
        data_df.groupby(data_df.index.to_period("M"))
        .apply(lambda x: x.index.min())
    )
    month_first_dates = month_first_dates.reindex(df_monthly.index.to_period("M"))
    df_chart.index = month_first_dates.values
    df_heikin.index = month_first_dates.values

    # Reset for plotting
    df_chart = df_chart.reset_index().rename(columns={"index": "Date"})
    df_heikin = df_heikin.reset_index().rename(columns={"index": "Date"})
else:  # Daily
    six_months_ago = pd.Timestamp.today() - pd.DateOffset(months=6)
    df_chart = df_chart[df_chart.index >= six_months_ago]
    df_chart = df_chart.reset_index().rename(columns={"index": "Date"})
    df_heikin = calculate_heikin_ashi(df_chart.copy())

 
if df_chart.empty or df_heikin.empty:
    st.warning("No data available for the selected timeframe.")
    st.stop()

df_chart.reset_index(inplace=True)
df_heikin.reset_index(inplace=True)

# Re-calculate signals on the resampled data
df_chart = calculate_signals(df_chart)

# --- Display OHLC for the correct chart type ---
if not df_chart.empty:
    last_row = df_chart.iloc[-1]
    if st.session_state.chart_type == "Heikin-Ashi":
        ohlc_data = {
            "Open": df_heikin["HA_Open"].iloc[-1],
            "High": df_heikin["HA_High"].iloc[-1],
            "Low": df_heikin["HA_Low"].iloc[-1],
            "Close": df_heikin["HA_Close"].iloc[-1]
        }
        ohlc_text = " | ".join([f"{k} (HA): {v:.2f}" for k, v in ohlc_data.items()])
        st.markdown(f"**Heikin-Ashi OHLC ({st.session_state.chart_timeframe}):** {ohlc_text}")

        real_ohlc_data = {
            "Open": last_row["Open"],
            "High": last_row["High"],
            "Low": last_row["Low"],
            "Close": last_row["Close"]
        }
        real_ohlc_text = " | ".join([f"{k} (Real): {v:.2f}" for k, v in real_ohlc_data.items()])
        st.markdown(f"**Real OHLC ({st.session_state.chart_timeframe}):** {real_ohlc_text}")
    else:
        ohlc_data = {
            "Open": last_row["Open"],
            "High": last_row["High"],
            "Low": last_row["Low"],
            "Close": last_row["Close"]
        }
        ohlc_text = " | ".join([f"{k}: {v:.2f}" for k, v in ohlc_data.items()])
        st.markdown(f"**OHLC ({st.session_state.chart_timeframe}):** {ohlc_text}")

# --- Unified Chart ---
fig = create_chart_figure(df_chart, df_heikin, st.session_state)
st.plotly_chart(fig, use_container_width=True)