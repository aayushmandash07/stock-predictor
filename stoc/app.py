import csv, os
from html import escape
import plotly.graph_objects as go
import streamlit as st
from data import search_stocks, get_prices
from analysis import add_indicators, decide, backtest
from news import get_news

st.set_page_config(layout="wide", page_title="Stock Check")

GREEN, RED, AMBER, GREY = "#22c55e", "#ef4444", "#f59e0b", "#9ca3af"

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, .stApp, input, button {font-family:'Inter',system-ui,sans-serif}
#MainMenu, footer, header[data-testid="stHeader"] {display:none}
.block-container {padding:1.5rem 2rem 2rem;max-width:1500px}
.hero {display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:1rem;
  background:#16181d;border:1px solid #262730;border-radius:12px;padding:1.5rem 1.75rem}
.muted {color:#9ca3af;font-size:.85rem}
.price {font-size:2.6rem;font-weight:700;line-height:1.2}
.badge {display:inline-block;padding:.55rem 1.2rem;border-radius:999px;font-weight:700;font-size:1.05rem}
.chips {display:flex;flex-wrap:wrap;gap:.5rem;margin:.25rem 0 .75rem}
.chip {border:1px solid #262730;border-radius:999px;padding:.3rem .8rem;font-size:.82rem}
.st-key-backtest, .st-key-newsfeed {background:#16181d;border:1px solid #262730;border-radius:12px;padding:1.25rem}
a.news {display:block;border:1px solid #262730;border-radius:12px;padding:1rem;background:#0e1014;
  text-decoration:none!important;color:#f3f4f6!important}
a.news:hover, a.news:focus-visible {border-color:#6b7280}
.tag {display:inline-block;border-radius:999px;padding:.1rem .6rem;font-size:.72rem;font-weight:600;margin-bottom:.4rem}
.headline {font-weight:600;line-height:1.4}
</style>""", unsafe_allow_html=True)

@st.cache_data(ttl=3600)
def find(text):
    return search_stocks(text)

@st.cache_data(ttl=900)
def load(symbol):
    return get_prices(symbol)

@st.cache_data(ttl=900)
def load_news(stock):
    return get_news(stock)

# Search bar
left, right = st.columns([1, 1.5])
query = left.text_input("Search a company or symbol", "Reliance")
if not query.strip():
    st.stop()
try:
    matches = find(query)
    if not matches:
        st.warning("No stock found. Try another name or the symbol.")
        st.stop()
    symbol, name = matches[right.selectbox("Pick the stock", list(matches))]
    raw, currency = load(symbol)
except Exception as e:
    st.error(f"Couldn't fetch data: {e}")
    st.stop()
if len(raw) < 250:
    st.error("This stock needs at least 250 trading days of history.")
    st.stop()
try:
    news = load_news(name)
except Exception:
    news = []
news_score = sum(n["score"] for n in news) / len(news) if news else None

df = add_indicators(raw)
label, checks = decide(df, news_score)
r = df.iloc[-1]
price, day = r.Close, df.index[-1].date()

# Verdict
if label.startswith("Yes"):
    verdict, colour = "BUY: entry conditions met", GREEN
elif label.startswith("No"):
    verdict, colour = "AVOID / EXIT", RED
else:
    verdict, colour = "HOLD / WAIT", AMBER

st.markdown(f"""<div class="hero">
<div><div class="headline">{escape(name)} <span class="muted">{escape(symbol)}</span></div>
<div class="price">{escape(currency)} {price:,.2f}</div><div class="muted">Close as of {day:%d %b %Y}</div></div>
<div style="text-align:right"><span class="badge" style="color:{colour};background:{colour}22;border:1px solid {colour}">{verdict}</span>
<div style="margin-top:.7rem"><span class="muted">Exit level</span> <b>{escape(currency)} {r.Exit:,.2f}</b></div></div>
</div>""", unsafe_allow_html=True)

chips = "".join(
    f'<span class="chip" style="color:{GREEN if ok else RED}">{"✓" if ok else "✗"} {escape(text)}</span>'
    for text, ok in checks.items())
with st.expander(f"{sum(map(bool, checks.values()))} of {len(checks)} entry checks pass", expanded=True):
    st.markdown(f'<div class="chips">{chips}</div>', unsafe_allow_html=True)
    st.caption("Enter only when all pass. Exit if the day closes at or below the exit level, which moves daily.")

main, side = st.columns([1.8, 1.2], gap="large")

with main:
    view = df.tail(365)
    fig = go.Figure()
    for col, title, line in [
        ("Close", "Close", dict(color="#f3f4f6", width=2.2)),
        ("SMA50", "50-day average", dict(color="#38bdf8", width=1.4)),
        ("SMA200", "200-day average", dict(color="#a78bfa", width=1.4)),
        ("Exit", "Exit level", dict(color=RED, width=1.4, dash="dash"))]:
        fig.add_trace(go.Scatter(x=view.index, y=view[col], name=title, line=line))
    fig.update_layout(template="plotly_dark", height=540, hovermode="x unified",
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      margin=dict(l=0, r=0, t=40, b=0), legend=dict(orientation="h", y=1.08))
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="#1f2229", side="right")
    st.plotly_chart(fig, width="stretch", theme=None, config={"displayModeBar": False})

    with st.container(key="backtest"):
        st.markdown("**Backtest of the price rules** (news not included, taxes ignored)")
        strategy, hold = backtest(df)
        a, b = st.columns(2)
        a.metric("Following rules", f"{strategy:.1%}", border=True)
        b.metric("Just holding", f"{hold:.1%}", border=True)
        if st.button("Save today's decision", type="primary"):
            new = not os.path.exists("signals.csv")
            with open("signals.csv", "a", newline="") as f:
                w = csv.writer(f)
                if new:
                    w.writerow(["date", "stock", "price", "decision", "news_score"])
                w.writerow([day.isoformat(), symbol, round(price, 2), label, news_score])
            st.success("Saved to signals.csv")

with side:
    with st.container(key="newsfeed"):
        st.markdown("**News, last 7 days**")
        with st.container(height=720, border=False):
            if not news:
                st.info("No headlines could be loaded, so the news check fails.")
            for n in news:
                title, sep, source = n["title"].rpartition(" - ")
                if not sep:
                    title, source = n["title"], "Google News"
                tag, c = (("Bullish", GREEN) if n["score"] > 0.15 else
                          ("Bearish", RED) if n["score"] < -0.15 else ("Neutral", GREY))
                st.markdown(
                    f'<a class="news" href="{escape(n["link"])}" target="_blank" rel="noopener">'
                    f'<span class="tag" style="color:{c};background:{c}22">{tag}</span>'
                    f'<div class="headline">{escape(title)}</div>'
                    f'<div class="muted">{escape(source)}</div></a>', unsafe_allow_html=True)

st.caption("Simple rules, not a prediction or financial advice.")
