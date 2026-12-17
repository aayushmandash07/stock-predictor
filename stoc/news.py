import re
from urllib.parse import quote
import feedparser
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

def get_news(name, limit=10):
    short = re.sub(r"[ ,]+(Limited|Ltd\.?|Inc\.?|Corporation|Corp\.?|PLC|plc)$", "", name)
    q = quote(f'"{short}" stock when:7d')
    feed = feedparser.parse(f"https://news.google.com/rss/search?q={q}&hl=en-IN&gl=IN&ceid=IN:en")
    vader = SentimentIntensityAnalyzer()
    return [{"title": e.title, "link": e.link, "score": vader.polarity_scores(e.title)["compound"]}
            for e in feed.entries[:limit]]
