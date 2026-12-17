import csv, os
import streamlit as st
from data import STOCKS, get_prices
from analysis import add_indicators, decide, backtest
from news import get_news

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

@st.cache_data(ttl=900)
def load_news(stock):
    return get_news(stock)

try:
    news = load_news(name)
except Exception:
    news = []
news_score = sum(n["score"] for n in news) / len(news) if news else None

df = add_indicators(raw)
label, checks = decide(df, news_score)
r = df.iloc[-1]
price, day = r.Close, df.index[-1].date().isoformat()

st.metric(f"Latest price ({day})", f"₹{price:,.2f}")
st.subheader(label)
for text, ok in checks.items():
    st.write(("✅ " if ok else "❌ ") + text)

st.write("**When to enter:** only when all five checks pass.")
st.write(f"**When to exit:** if the day closes at or below ₹{r.Exit:,.2f}. This level moves, so check it daily.")
st.caption("Simple rules, not a prediction or financial advice.")
st.line_chart(df[["Close", "SMA50", "SMA200", "Exit"]].tail(365))

st.write("**News from the last 7 days**")
if not news:
    st.write("No headlines could be loaded, so the news check fails.")
for n in news:
    mark = "🟢" if n["score"] > 0.15 else "🔴" if n["score"] < -0.15 else "⚪"
    st.markdown(f"{mark} [{n['title']}]({n['link']})")

strategy, hold = backtest(df)
st.write("**Backtest of the price rules** (news not included)")
a, b = st.columns(2)
a.metric("Following the rules", f"{strategy:.1%}")
b.metric("Just holding the stock", f"{hold:.1%}")

if st.button("Save today's decision"):
    new = not os.path.exists("signals.csv")
    with open("signals.csv", "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["date", "stock", "price", "decision", "news_score"])
        w.writerow([day, name, round(price, 2), label, news_score])
    st.success("Saved to signals.csv")
