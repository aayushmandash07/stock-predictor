import yfinance as yf

def search_stocks(query):
    """Return {label: (symbol, name)} for shares and ETFs matching the query."""
    found = {}
    for q in yf.Search(query, max_results=10).quotes:
        if q.get("quoteType") not in ("EQUITY", "ETF"):
            continue
        symbol = q["symbol"]
        name = q.get("longname") or q.get("shortname") or symbol
        found[f"{name} ({symbol}, {q.get('exchDisp', '')})"] = (symbol, name)
    return found

def get_prices(symbol):
    t = yf.Ticker(symbol)
    df = t.history(period="3y", auto_adjust=True).dropna(subset=["Close"])
    return df, t.history_metadata.get("currency", "")
