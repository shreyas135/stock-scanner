from datetime import date
import os
from typing import List
from jugaad_data.nse import stock_csv
import pandas as pd
from .utils import DATA_DIR, STOCKS_FILE, ist_today_date


def load_symbols() -> List[str]:
    symbols = []
    with open(STOCKS_FILE, 'r', encoding='utf-8') as f:
        for line in f:
            s = line.strip()
            if s and not s.startswith('#'):
                symbols.append(s)
    return symbols


def csv_path(symbol: str) -> str:
    return os.path.join(DATA_DIR, f"{symbol.upper()}.csv")


def fetch_symbol(symbol: str, from_year: int = 2020) -> str:
    """Fetch (or refresh) CSV for a single symbol up to today in IST."""
    out_path = csv_path(symbol)
    from_dt = date(from_year, 1, 1)
    to_dt = ist_today_date()
    # Jugaad expects python date; ensure <= today
    stock_csv(symbol=symbol.upper(), from_date=from_dt, to_date=to_dt, series="EQ", output=out_path)
    return out_path


def fetch_all(symbols: List[str] | None = None, from_year: int = 2020) -> list[str]:
    if symbols is None:
        symbols = load_symbols()
    paths = []
    for sy in symbols:
        try:
            p = fetch_symbol(sy, from_year=from_year)
            paths.append(p)
        except Exception as e:
            print(f"Fetch failed for {sy}: {e}")
    return paths


def load_csv(symbol: str) -> pd.DataFrame:
    path = csv_path(symbol)
    if not os.path.exists(path):
        raise FileNotFoundError(f"CSV not found for {symbol}. Run fetch first.")
    df = pd.read_csv(path)
    # Normalize columns expected from Jugaad
    # Expected columns: DATE, OPEN, HIGH, LOW, CLOSE, VOLUME
    # Sometimes lowercase; standardize
    df.columns = [c.upper() for c in df.columns]
    # Rename if present
    rename_map = {
        'TOTTRDQTY': 'VOLUME',
        'TOTALTRADES': 'TRADES',
    }
    for k, v in rename_map.items():
        if k in df.columns and v not in df.columns:
            df[v] = df[k]
    # Parse date
    if 'DATE' in df.columns:
        df['DATE'] = pd.to_datetime(df['DATE']).dt.date
    df = df.sort_values('DATE').reset_index(drop=True)
    return df
