import os

from sqlalchemy import create_engine, text

DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql+psycopg://market:market@localhost:5433/market",
)

engine = create_engine(DATABASE_URL, pool_pre_ping=True)


def create_tables():
    with engine.begin() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS watchlist (
                email  TEXT NOT NULL,
                symbol TEXT NOT NULL,
                PRIMARY KEY (email, symbol)
            )
        """))
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS prices (
                symbol TEXT NOT NULL,
                day    DATE NOT NULL,
                open   DOUBLE PRECISION NOT NULL,
                high   DOUBLE PRECISION NOT NULL,
                low    DOUBLE PRECISION NOT NULL,
                close  DOUBLE PRECISION NOT NULL,
                volume BIGINT NOT NULL,
                PRIMARY KEY (symbol, day)
            )
        """))