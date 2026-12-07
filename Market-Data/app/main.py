from fastapi import FastAPI, HTTPException, Response
from sqlalchemy import text

from app.db import create_tables, engine
from app.fonte import download_prices, save_prices

create_tables()

app = FastAPI(title="market-data")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/watchlist/{email}/{symbol}")
def follow(email: str, symbol: str, response: Response):
    symbol = symbol.upper()

    try:
        rows = download_prices(symbol, "1mo")
    except Exception:
        raise HTTPException(status_code=503, detail="fonte dei prezzi non disponibile, riprova")

    if not rows:
        raise HTTPException(status_code=404, detail="simbolo sconosciuto")

    save_prices(rows)

    with engine.begin() as conn:
        inserted = conn.execute(
            text("""
                INSERT INTO watchlist (email, symbol)
                VALUES (:email, :symbol)
                ON CONFLICT (email, symbol) DO NOTHING
                RETURNING symbol
            """),
            {"email": email, "symbol": symbol},
        ).first()

    if inserted:
        response.status_code = 201
    else:
        response.status_code = 200
    return {"email": email, "symbol": symbol, "days_saved": len(rows)}


@app.get("/watchlist/{email}")
def get_watchlist(email: str):
    with engine.begin() as conn:
        symbols = conn.execute(
            text("SELECT symbol FROM watchlist WHERE email = :email ORDER BY symbol"),
            {"email": email},
        ).scalars().all()
    return {"email": email, "symbols": symbols}