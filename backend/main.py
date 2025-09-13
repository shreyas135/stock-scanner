# main.py - Backend for Stock Scanner (OHLC + Volume + VolumeColor)

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import pandas as pd
import os
import glob
from typing import Dict

app = FastAPI()

# --- CORS ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DATA_DIR = "data-yf"  # Folder where your CSVs are stored


# ---------- Routes ----------
@app.get("/stock/{symbol}")
def get_stock(symbol: str) -> Dict:
    """Return raw stock data with OHLC + Volume + VolumeColor."""
    fpath = os.path.join(DATA_DIR, f"{symbol}.csv")
    if not os.path.exists(fpath):
        return {"status": "error", "message": "CSV not found"}

    df = pd.read_csv(fpath)

    # Normalize column names (upper/lower → proper case)
    df.columns = [c.strip().capitalize() for c in df.columns]

    # Keep only required columns
    required_cols = ["Date", "Open", "High", "Low", "Close", "Volume"]
    df = df[[c for c in required_cols if c in df.columns]]

    # Convert Date properly
    if "Date" in df.columns:
        df["Date"] = pd.to_datetime(df["Date"], errors="coerce")  # coerce bad dates to NaT
        df = df.dropna(subset=["Date"])  # remove rows with invalid dates
        df["Date"] = df["Date"].dt.strftime("%Y-%m-%d")  # return as string in ISO format

    # Add VolumeColor (green if Close >= Open else red)
    if {"Open", "Close", "Volume"}.issubset(df.columns):
        df["VolumeColor"] = df.apply(
            lambda row: "green" if row["Close"] >= row["Open"] else "red", axis=1
        )

    return {
        "status": "ok",
        "symbol": symbol,
        "rows": df.to_dict(orient="records"),
    }


@app.get("/scan")
def scan_stocks() -> Dict:
    """Dummy scan - just lists available stocks (no logic)."""
    files = glob.glob(os.path.join(DATA_DIR, "*.csv"))
    symbols = [os.path.basename(f).replace(".csv", "") for f in files]

    return {
        "status": "ok",
        "count": len(symbols),
        "symbols": symbols
    }
