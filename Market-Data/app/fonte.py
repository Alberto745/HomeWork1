from time import sleep
 
import yfinance as yf
from sqlalchemy.orm import Session
 
from app.config import YFINANCE_ATTEMPTS, YFINANCE_PAUSE, YFINANCE_TIMEOUT
from app.logger import logger
from app.models import Price
 
 
def download_prices(symbol: str, period: str) -> list[dict]:
    '''
    :param symbol: il simbolo del titolo (es. AAPL)
    :param period: quanti giorni scaricare, nel formato di yfinance (es. "5d", "1mo")
    :return: una lista di dizionari, uno per giorno di borsa; vuota se il simbolo non esiste
    '''
    for attempt in range(1, YFINANCE_ATTEMPTS + 1):
        try:
            history = yf.Ticker(symbol).history(period=period, timeout=YFINANCE_TIMEOUT)
            break
        except Exception as e:
            logger.warning(f"yfinance attempt {attempt} for {symbol} failed: {e}")
            if attempt == YFINANCE_ATTEMPTS:
                raise
            sleep(YFINANCE_PAUSE * attempt)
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
    '''
    :param session: la sessione del database di market-data
    :param rows: i prezzi da salvare; quelli già presenti vengono aggiornati (upsert)
    '''
    for row in rows:
        session.merge(Price(**row))
    session.commit()