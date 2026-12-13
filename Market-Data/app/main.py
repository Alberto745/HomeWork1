import time
import uuid
from contextlib import asynccontextmanager
from datetime import date, datetime
from zoneinfo import ZoneInfo
 
from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
 
from app.config import COLLECTION_TIMEZONE, STALE_DAYS
from app.db import Base, engine, get_session
from app.fonte import download_prices, save_prices
from app.logger import logger
from app.models import CollectionRun, Price, Watchlist
from app.raccolta import collect_all, start_collector
 
Base.metadata.create_all(engine)
 
 
@asynccontextmanager
async def lifespan(app: FastAPI):
    start_collector()
    yield
 
 
app = FastAPI(title="market-data", lifespan=lifespan)
 
 
@app.middleware("http")
async def log_requests(request: Request, call_next):
    '''
    Gira intorno a ogni richiesta: legge (o crea) il request id, misura il tempo
    e scrive una riga di log con metodo, percorso ed esito.
    '''
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    start = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - start) * 1000
    logger.info(f"[{request_id}] {request.method} {request.url.path} -> {response.status_code} ({elapsed_ms:.0f} ms)")
    response.headers["X-Request-ID"] = request_id
    return response
 
 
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
    stale: bool
 
 
class CollectionOut(BaseModel):
    started_at: datetime
    finished_at: datetime
    symbols_ok: int
    symbols_failed: int
 
 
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
    except Exception as e:
        logger.error(f"price source not reachable for {symbol}: {e}")
        raise HTTPException(status_code=503, detail="fonte dei prezzi non raggiungibile, riprova")
    if not rows:
        logger.warning(f"unknown symbol: {symbol}")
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
    logger.info(f"{email} follows {symbol}, {len(rows)} days of prices saved")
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
        logger.info(f"{email} stopped following {symbol}")
 
 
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
    today = datetime.now(ZoneInfo(COLLECTION_TIMEZONE)).date()
    stale = (today - price.day).days > STALE_DAYS
    if stale:
        logger.warning(f"stale price for {symbol}: last close is from {price.day}")
    return LastPriceOut(symbol=price.symbol, day=price.day, close=price.close, stale=stale)
 
 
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
 
 
@app.post("/collections", response_model=CollectionOut, status_code=201)
def run_collection():
    return collect_all()
 
 
@app.get("/collections/last", response_model=CollectionOut)
def last_collection(session: Session = Depends(get_session)):
    run = session.scalars(
        select(CollectionRun).order_by(CollectionRun.id.desc()).limit(1)
    ).first()
    if run is None:
        raise HTTPException(status_code=404, detail="nessuna raccolta ancora eseguita")
    return run