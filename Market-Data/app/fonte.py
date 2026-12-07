import yfinance as yf
from sqlalchemy import text

from app.db import engine


def download_prices(symbol, period):
    data = yf.Ticker(symbol).history(period=period)
    rows = []
    for day, r in data.iterrows():
        rows.append({
            "symbol": symbol,
            "day": day.date(),
            "open": float(r["Open"]),
            "high": float(r["High"]),
            "low": float(r["Low"]),
            "close": float(r["Close"]),
            "volume": int(r["Volume"]),
        })
    return rows


def save_prices(rows):
    if not rows:
        return
    with engine.begin() as conn:
        conn.execute(
            text("""
                INSERT INTO prices (symbol, day, open, high, low, close, volume)
                VALUES (:symbol, :day, :open, :high, :low, :close, :volume)
                ON CONFLICT (symbol, day) DO UPDATE SET
                    open = EXCLUDED.open,
                    high = EXCLUDED.high,
                    low = EXCLUDED.low,
                    close = EXCLUDED.close,
                    volume = EXCLUDED.volume
            """),
            rows,
        )