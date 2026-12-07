import yfinance as yf
from sqlalchemy.orm import Session

from app.models import Price


def download_prices(symbol: str, period: str) -> list[dict]:
    history = yf.Ticker(symbol).history(period=period)
    rows = []
    for day, values in history.iterrows():
        rows.append({
            "symbol": symbol,
            "day": day.date(),
            "open": float(values["Open"]),
            "high": float(values["High"]),
            "low": float(values["Low"]),
            "close": float(values["Close"]),
            "volume": int(values["Volume"]),
        })
    return rows


def save_prices(session: Session, rows: list[dict]) -> None:
    for row in rows:
        session.merge(Price(**row))
    session.commit()