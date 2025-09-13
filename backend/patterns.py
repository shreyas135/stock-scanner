import pandas as pd

# Simple candle pattern detectors without TA-Lib

def bullish_engulfing(df: pd.DataFrame) -> bool:
    if len(df) < 2:
        return False
    prev = df.iloc[-2]
    cur = df.iloc[-1]
    prev_red = prev['CLOSE'] < prev['OPEN']
    cur_green = cur['CLOSE'] > cur['OPEN']
    body_prev_low = min(prev['OPEN'], prev['CLOSE'])
    body_prev_high = max(prev['OPEN'], prev['CLOSE'])
    body_cur_low = min(cur['OPEN'], cur['CLOSE'])
    body_cur_high = max(cur['OPEN'], cur['CLOSE'])
    return prev_red and cur_green and (body_cur_low <= body_prev_low) and (body_cur_high >= body_prev_high)


def bearish_engulfing(df: pd.DataFrame) -> bool:
    if len(df) < 2:
        return False
    prev = df.iloc[-2]
    cur = df.iloc[-1]
    prev_green = prev['CLOSE'] > prev['OPEN']
    cur_red = cur['CLOSE'] < cur['OPEN']
    body_prev_low = min(prev['OPEN'], prev['CLOSE'])
    body_prev_high = max(prev['OPEN'], prev['CLOSE'])
    body_cur_low = min(cur['OPEN'], cur['CLOSE'])
    body_cur_high = max(cur['OPEN'], cur['CLOSE'])
    return prev_green and cur_red and (body_cur_low <= body_prev_low) and (body_cur_high >= body_prev_high)


def hammer(df: pd.DataFrame) -> bool:
    if len(df) < 1:
        return False
    c = df.iloc[-1]
    body = abs(c['CLOSE'] - c['OPEN'])
    high = c['HIGH']
    low = c['LOW']
    upper = high - max(c['CLOSE'], c['OPEN'])
    lower = min(c['CLOSE'], c['OPEN']) - low
    return lower > body * 2 and upper < body and c['CLOSE'] > c['OPEN']


def shooting_star(df: pd.DataFrame) -> bool:
    if len(df) < 1:
        return False
    c = df.iloc[-1]
    body = abs(c['CLOSE'] - c['OPEN'])
    high = c['HIGH']
    low = c['LOW']
    upper = high - max(c['CLOSE'], c['OPEN'])
    lower = min(c['CLOSE'], c['OPEN']) - low
    return upper > body * 2 and lower < body and c['CLOSE'] < c['OPEN']


def doji(df: pd.DataFrame, tol: float = 0.001) -> bool:
    if len(df) < 1:
        return False
    c = df.iloc[-1]
    rng = c['HIGH'] - c['LOW']
    if rng == 0:
        return False
    return abs(c['CLOSE'] - c['OPEN']) <= tol * rng


def morning_star(df: pd.DataFrame) -> bool:
    if len(df) < 3:
        return False
    a, b, c = df.iloc[-3], df.iloc[-2], df.iloc[-1]
    return (
        a['CLOSE'] < a['OPEN'] and  # bearish
        abs(b['CLOSE'] - b['OPEN']) < abs(a['OPEN'] - a['CLOSE']) * 0.5 and  # small body
        c['CLOSE'] > c['OPEN'] and c['CLOSE'] > (a['OPEN'] + a['CLOSE'])/2
    )


def evening_star(df: pd.DataFrame) -> bool:
    if len(df) < 3:
        return False
    a, b, c = df.iloc[-3], df.iloc[-2], df.iloc[-1]
    return (
        a['CLOSE'] > a['OPEN'] and  # bullish
        abs(b['CLOSE'] - b['OPEN']) < abs(a['OPEN'] - a['CLOSE']) * 0.5 and  # small body
        c['CLOSE'] < c['OPEN'] and c['CLOSE'] < (a['OPEN'] + a['CLOSE'])/2
    )


def detect_patterns(df: pd.DataFrame) -> list[str]:
    pats = []
    if bullish_engulfing(df):
        pats.append('Bullish Engulfing')
    if bearish_engulfing(df):
        pats.append('Bearish Engulfing')
    if hammer(df):
        pats.append('Hammer')
    if shooting_star(df):
        pats.append('Shooting Star')
    if doji(df):
        pats.append('Doji')
    if morning_star(df):
        pats.append('Morning Star')
    if evening_star(df):
        pats.append('Evening Star')
    return pats
