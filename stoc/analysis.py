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
    return df

def verdict(df):
    r = df.iloc[-1]
    checks = [
        (r.Close > r.SMA50, "Price is above its 50-day average", "Price is at or below its 50-day average"),
        (r.SMA50 > r.SMA200, "50-day average is above the 200-day (uptrend)", "50-day average is not above the 200-day (weak trend)"),
    ]
    score = sum(1 if ok else -1 for ok, _, _ in checks)
    reasons = [yes if ok else no for ok, yes, no in checks]
    if r.RSI > 70:
        score -= 1
        reasons.append(f"RSI {r.RSI:.0f}: may be overbought")
    elif r.RSI < 30:
        score += 1
        reasons.append(f"RSI {r.RSI:.0f}: may be oversold")
    else:
        reasons.append(f"RSI {r.RSI:.0f}: neutral")
    label = "Leans buy" if score >= 2 else "Leans sell" if score <= -2 else "Hold / wait"
    return label, score, reasons

def backtest(df, cost=0.002):
    """Hold while 50-day > 200-day, else cash. Acts the next day. Taxes not included."""
    d = df.dropna(subset=["SMA200"])
    pos = (d.SMA50 > d.SMA200).astype(int).shift(1).fillna(0)
    ret = d.Close.pct_change().fillna(0)
    trades = pos.diff().abs().fillna(0)
    strategy = np.prod(1 + pos * ret - trades * cost) - 1
    hold = np.prod(1 + ret) - 1
    return strategy, hold