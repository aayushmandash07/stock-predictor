import csv, os
import streamlit as st
from data import STOCKS, get_prices
from analysis import add_indicators, verdict, backtest

st.set_page_config(page_title="My stock check")
st.title("My stock check")
name = st.selectbox("Stock", list(STOCKS))

@st.cache_data(ttl=900)
def load(symbol):
    return get_prices(symbol)

try:
    raw = load(STOCKS[name])
except Exception as e:
    st.error(f"Couldn't fetch prices: {e}")
    st.stop()
if len(raw) < 250:
    st.error("Not enough price data came back. Try again in a few minutes.")
    st.stop()

df = add_indicators(raw)
label, score, reasons = verdict(df)
price, day = df.Close.iloc[-1], df.index[-1].date().isoformat()

st.metric(f"Latest price ({day})", f"₹{price:,.2f}")
st.subheader(label)
for r in reasons:
    st.write("- " + r)
st.caption("Based on price trends only. No news yet. Not financial advice.")
st.line_chart(df[["Close", "SMA50", "SMA200"]].tail(365))

strategy, hold = backtest(df)
st.write("**Backtest of the 50/200-day rule** (not the full verdict)")
a, b = st.columns(2)
a.metric("Following the rule", f"{strategy:.1%}")
b.metric("Just holding the stock", f"{hold:.1%}")

if st.button("Save today's verdict"):
    new = not os.path.exists("history.csv")
    with open("history.csv", "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["date", "stock", "price", "verdict", "score"])
        w.writerow([day, name, round(price, 2), label, score])
    st.success("Saved to history.csv")