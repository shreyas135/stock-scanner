# Scanner

Scan your NSE watchlist for **strong bullish or bearish** setups each morning using RSI, MACD, breakouts/breakdowns, volume spikes, and candlestick patterns.

## 1) Install

```bash
# Create & activate venv (Windows PowerShell)
python -m venv .venv
. .venv/Scripts/Activate.ps1

# Install deps
pip install -r requirements.txt


Run Backend
C:\Work\stock-scanner> uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000

Run Frontend
C:\Work\stock-scanner> streamlit run .\frontend\Dashboard.py

Open 127.0.0.1 --port 8000 in browser