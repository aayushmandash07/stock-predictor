import yfinance as yf

STOCKS = {"Reliance": "RELIANCE.NS", "TCS": "TCS.NS", "Tata Steel": "TATASTEEL.NS", "Kalyan Jewellers": "KALYANKJIL.NS"}

def get_prices(symbol):
    df = yf.Ticker(symbol).history(period="3y", auto_adjust=True)
    return df.dropna(subset=["Close"])
