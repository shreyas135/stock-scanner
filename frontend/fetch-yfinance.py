import yfinance as yf
import pandas as pd

# Create a list of stock tickers
stock_list = ["RELIANCE.NS", "TCS.NS"]

# Download data for all stocks in the list
df_india = yf.download(
    tickers=stock_list,
    period="3mo",
    interval="1d",
    auto_adjust=True
)

# Print the DataFrame to see the multi-level index
print(df_india.head())

# To access data for a single stock, you can use the multi-level columns
reliance_data = df_india["Close"]["RELIANCE.NS"]
tcs_data = df_india["Volume"]["TCS.NS"]