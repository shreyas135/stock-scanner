from dataclasses import dataclass
import pandas as pd
from .indicators import add_indicators, last_macd_crossover
from .patterns import detect_patterns


@dataclass
class ScanResult:
    symbol: str
    date: str
    bias: str  # 'Bullish' | 'Bearish' | 'Neutral'
    rsi: float
    macd: float
    macd_sig: float
    volume: float
    close: float
    reason: list[str]
    patterns: list[str]


def evaluate_bias(df: pd.DataFrame) -> tuple[str, list[str]]:
    """Return bias and reasons using user rules."""
    reasons = []
    latest = df.iloc[-1]
    rsi_ok_bull = latest['RSI_14'] > 50
    rsi_ok_bear = latest['RSI_14'] < 50

    macd_cross = last_macd_crossover(df, lookback=5)
    if macd_cross == 1:
        reasons.append('Recent MACD bullish crossover')
    elif macd_cross == -1:
        reasons.append('Recent MACD bearish crossover')

    breakout = latest['CLOSE'] > df['HIGH_20'].iloc[-2] if len(df) > 1 else False
    breakdown = latest['CLOSE'] < df['LOW_20'].iloc[-2] if len(df) > 1 else False
    vol_spike = latest['VOLUME'] > 1.5 * latest['VOL_AVG_20']

    bias = 'Neutral'
    if rsi_ok_bull and macd_cross == 1 and (breakout or vol_spike):
        reasons.extend([m for m in ['RSI > 50', 'Breakout above 20D high' if breakout else None, 'Volume spike > 1.5x' if vol_spike else None] if m])
        bias = 'Bullish'
    elif rsi_ok_bear and macd_cross == -1 and (breakdown or vol_spike):
        reasons.extend([m for m in ['RSI < 50', 'Breakdown below 20D low' if breakdown else None, 'Volume spike > 1.5x' if vol_spike else None] if m])
        bias = 'Bearish'

    return bias, reasons


def scan_symbol(symbol: str, df_raw: pd.DataFrame) -> ScanResult:
    df = add_indicators(df_raw)
    pats = detect_patterns(df)
    bias, reasons = evaluate_bias(df)
    latest = df.iloc[-1]
    return ScanResult(
        symbol=symbol.upper(),
        date=str(latest['DATE']),
        bias=bias,
        rsi=float(latest['RSI_14']),
        macd=float(latest['MACD']),
        macd_sig=float(latest['MACD_SIG']),
        volume=float(latest['VOLUME']),
        close=float(latest['CLOSE']),
        reason=reasons,
        patterns=pats,
    )


def scan_market(loader, symbols: list[str]) -> list[ScanResult]:
    results: list[ScanResult] = []
    for sy in symbols:
        try:
            df = loader(sy)
            if len(df) < 50:
                continue
            res = scan_symbol(sy, df)
            results.append(res)
        except Exception as e:
            print(f"Scan failed for {sy}: {e}")
    return results


def to_dataframe(results: list[ScanResult]) -> pd.DataFrame:
    rows = []
    for r in results:
        rows.append({
            'Symbol': r.symbol,
            'Date': r.date,
            'Bias': r.bias,
            'Close': r.close,
            'RSI_14': r.rsi,
            'MACD': r.macd,
            'MACD_SIG': r.macd_sig,
            'Volume': r.volume,
            'Reasons': '; '.join(r.reason),
            'Patterns': ', '.join(r.patterns),
        })
    df = pd.DataFrame(rows)
    if not df.empty:
        df = df.sort_values(['Bias', 'Date', 'Symbol'], ascending=[True, False, True])
    return df
