from datetime import date

from fastapi import Depends, FastAPI, HTTPException, Query, Response
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import Base, engine, get_session
from app.fonte import download_prices, save_prices
from app.models import Price, Watchlist

Base.metadata.create_all(engine)

app = FastAPI(title="market-data")


class FollowOut(BaseModel):
    email: str
    symbol: str
    days_saved: int


class WatchlistOut(BaseModel):
    email: str
    symbols: list[str]


class LastPriceOut(BaseModel):
    symbol: str
    day: date
    close: float


class AverageOut(BaseModel):
    symbol: str
    days_requested: int
    days_used: int
    average: float


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/watchlist/{email}/{symbol}", response_model=FollowOut, status_code=201)
def follow(email: str, symbol: str, response: Response, session: Session = Depends(get_session)):
    symbol = symbol.upper()
    try:
        rows = download_prices(symbol, "1mo")
    except Exception:
        raise HTTPException(status_code=503, detail="fonte dei prezzi non raggiungibile, riprova")
    if not rows:
        raise HTTPException(status_code=404, detail="simbolo sconosciuto")
    try:
        save_prices(session, rows)
    except IntegrityError:
        session.rollback()
    if session.get(Watchlist, (email, symbol)) is not None:
        response.status_code = 200
    else:
        session.add(Watchlist(email=email, symbol=symbol))
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
            response.status_code = 200
    return FollowOut(email=email, symbol=symbol, days_saved=len(rows))


@app.get("/watchlist/{email}", response_model=WatchlistOut)
def get_watchlist(email: str, session: Session = Depends(get_session)):
    symbols = session.scalars(
        select(Watchlist.symbol)
        .where(Watchlist.email == email)
        .order_by(Watchlist.symbol)
    ).all()
    return WatchlistOut(email=email, symbols=symbols)


@app.delete("/watchlist/{email}/{symbol}", status_code=204)
def unfollow(email: str, symbol: str, session: Session = Depends(get_session)):
    symbol = symbol.upper()
    followed = session.get(Watchlist, (email, symbol))
    if followed is not None:
        session.delete(followed)
        session.commit()


@app.get("/prices/{symbol}/last", response_model=LastPriceOut)
def last_price(symbol: str, session: Session = Depends(get_session)):
    symbol = symbol.upper()
    price = session.scalars(
        select(Price)
        .where(Price.symbol == symbol)
        .order_by(Price.day.desc())
        .limit(1)
    ).first()
    if price is None:
        raise HTTPException(status_code=404, detail="nessun prezzo per questo simbolo")
    return price


@app.get("/prices/{symbol}/average", response_model=AverageOut)
def average_price(symbol: str, days: int = Query(default=5, ge=1), session: Session = Depends(get_session)):
    symbol = symbol.upper()
    closes = session.scalars(
        select(Price.close)
        .where(Price.symbol == symbol)
        .order_by(Price.day.desc())
        .limit(days)
    ).all()
    if not closes:
        raise HTTPException(status_code=404, detail="nessun prezzo per questo simbolo")
    return AverageOut(
        symbol=symbol,
        days_requested=days,
        days_used=len(closes),
        average=round(sum(closes) / len(closes), 2),
    )