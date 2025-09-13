import pandas as pd
import pandas_ta as ta

def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    # Normalize column names
    df.columns = [c.strip() for c in df.columns]
    col_map = {}
    for c in df.columns:
        if c.lower() == "date":
            col_map[c] = "Date"
        elif c.lower() == "open":
            col_map[c] = "Open"
        elif c.lower() == "high":
            col_map[c] = "High"
        elif c.lower() == "low":
            col_map[c] = "Low"
        elif c.lower() == "close":
            col_map[c] = "Close"
        elif c.lower() == "volume":
            col_map[c] = "Volume"
    df.rename(columns=col_map, inplace=True)

    # Convert Date
    if 'Date' in df.columns:
        df['Date'] = pd.to_datetime(df['Date'])

    # Compute indicators safely
    try:
        df['EMA_50'] = ta.ema(df['Close'], length=50)
        df['EMA_200'] = ta.ema(df['Close'], length=200)
        df['RSI_14'] = ta.rsi(df['Close'], length=14)
        macd = ta.macd(df['Close'])
        df['MACD'] = macd['MACD_12_26_9']
        df['MACD_signal'] = macd['MACDs_12_26_9']
    except Exception:
        df['EMA_50'] = df.get('EMA_50', pd.NA)
        df['EMA_200'] = df.get('EMA_200', pd.NA)
        df['RSI_14'] = df.get('RSI_14', pd.NA)
        df['MACD'] = df.get('MACD', pd.NA)
        df['MACD_signal'] = df.get('MACD_signal', pd.NA)

    return df


def last_macd_crossover(df: pd.DataFrame, lookback: int = 5):
    """Return +1 for recent bullish crossover, -1 for bearish, 0 otherwise within lookback bars."""
    macd = df['MACD']
    sig = df['MACD_SIG']
    cross = (macd - sig)
    # Sign change detection
    sign = (cross > 0).astype(int) - (cross < 0).astype(int)
    # cross from - to + => bullish
    changes = sign.diff()
    recent = changes.tail(lookback)
    if (recent > 0).any():
        return 1
    if (recent < 0).any():
        return -1
    return 0
