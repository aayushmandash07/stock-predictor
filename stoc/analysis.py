import numpy as np

def add_indicators(df):
    df = df.copy()
    c = df["Close"]
    df["SMA50"] = c.rolling(50).mean()
    df["SMA200"] = c.rolling(200).mean()
    d = c.diff()
    gain = d.clip(lower=0).ewm(alpha=1/14, adjust=False, min_periods=14).mean()
    loss = (-d.clip(upper=0)).ewm(alpha=1/14, adjust=False, min_periods=14).mean()
    df["RSI"] = 100 - 100 / (1 + gain / loss)
    # Exit level: the higher of the 200-day average and 10% under the 60-day high
    df["Exit"] = np.maximum(df["SMA200"], c.rolling(60).max() * 0.9)
    df["Entry"] = (c > df.SMA50) & (df.SMA50 > df.SMA200) & (df.RSI < 70) & (c > df.Exit)
    return df

def decide(df, news_score):
    """news_score is the average headline score (-1 to 1), or None if there is no news."""
    r = df.iloc[-1]
    checks = {
        "Price is above its 50-day average": r.Close > r.SMA50,
        "50-day average is above the 200-day (uptrend)": r.SMA50 > r.SMA200,
        f"RSI is below 70, so not overheated (now {r.RSI:.0f})": r.RSI < 70,
        "Price is above the exit level": r.Close > r.Exit,
        "News is not negative": news_score is not None and news_score > -0.15,
    }
    if r.Close <= r.Exit:
        label = "No: don't invest. If you hold it, the exit signal is on"
    elif all(checks.values()):
        label = "Yes: entry conditions are met"
    else:
        label = "Wait: not a good entry yet. If you hold it, no exit signal"
    return label, checks

def backtest(df, cost=0.002):
    """Price rules only (no news). Acts the next day. Taxes not included."""
    d = df.dropna(subset=["SMA200"])
    held, pos = 0, []
    for r in d.itertuples():
        if held and r.Close <= r.Exit:
            held = 0
        elif not held and r.Entry:
            held = 1
        pos.append(held)
    d = d.assign(pos=pos)
    p = d.pos.shift(1).fillna(0)
    ret = d.Close.pct_change().fillna(0)
    strategy = np.prod(1 + p * ret - p.diff().abs().fillna(0) * cost) - 1
    return strategy, np.prod(1 + ret) - 1
