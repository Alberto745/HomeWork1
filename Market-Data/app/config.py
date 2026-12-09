import os

'''DATABASE'''
DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql+psycopg://market:market@localhost:5433/market"
)

'''FONTE ESTERNA (yfinance)'''
YFINANCE_TIMEOUT = float(os.environ.get("YFINANCE_TIMEOUT", "10"))
YFINANCE_ATTEMPTS = int(os.environ.get("YFINANCE_ATTEMPTS", "3"))
YFINANCE_PAUSE = float(os.environ.get("YFINANCE_PAUSE", "2"))

'''RACCOLTA GIORNALIERA'''
COLLECTION_TIMEZONE = os.environ.get("COLLECTION_TIMEZONE", "Europe/Rome")
COLLECTION_HOUR = int(os.environ.get("COLLECTION_HOUR", "22"))
COLLECTION_MINUTE = int(os.environ.get("COLLECTION_MINUTE", "30"))
COLLECTION_PERIOD = os.environ.get("COLLECTION_PERIOD", "5d")

'''PREZZI VECCHI'''
STALE_DAYS = int(os.environ.get("STALE_DAYS", "3"))