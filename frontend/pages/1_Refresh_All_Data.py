import streamlit as st
from common_stock_utils import fetch_all_stocks_data

st.set_page_config(page_title="Refresh All Data", page_icon="🔄", layout="centered")
st.title("Refresh All Stock Data")

st.info("Click the button below to refresh and fetch latest data for all stocks in your list.")

if st.button("🔄 Refresh All Data"):
    status_msgs = fetch_all_stocks_data()
    st.success("Refresh complete!")
    for msg in status_msgs:
        st.write(msg)
