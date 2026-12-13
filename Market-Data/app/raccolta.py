import threading
from datetime import datetime, timedelta
from time import sleep
from zoneinfo import ZoneInfo
 
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
 
from app.config import COLLECTION_HOUR, COLLECTION_MINUTE, COLLECTION_PERIOD, COLLECTION_TIMEZONE
from app.db import SessionLocal
from app.fonte import download_prices, save_prices
from app.logger import logger
from app.models import CollectionRun, Watchlist
 
TIMEZONE = ZoneInfo(COLLECTION_TIMEZONE)
 
 
def collect_all() -> CollectionRun:
    '''
    Scarica gli ultimi giorni di prezzi di ogni simbolo seguito da almeno un utente.
    Un simbolo che fallisce non ferma gli altri.
    :return: la riga di collection_runs con l'esito della raccolta
    '''
    started_at = datetime.now(TIMEZONE)
    symbols_ok = 0
    symbols_failed = 0
    with SessionLocal() as session:
        symbols = session.scalars(select(Watchlist.symbol).distinct()).all()
        logger.info(f"collection started: {len(symbols)} symbols")
        for symbol in symbols:
            try:
                rows = download_prices(symbol, COLLECTION_PERIOD)
                save_prices(session, rows)
                symbols_ok += 1
            except IntegrityError:
                session.rollback()
                symbols_ok += 1
            except Exception as e:
                session.rollback()
                symbols_failed += 1
                logger.error(f"collection failed for {symbol}: {e}")
        run = CollectionRun(
            started_at=started_at,
            finished_at=datetime.now(TIMEZONE),
            symbols_ok=symbols_ok,
            symbols_failed=symbols_failed,
        )
        session.add(run)
        session.commit()
        session.refresh(run)
    logger.info(f"collection finished: {symbols_ok} ok, {symbols_failed} failed")
    return run
 
 
def seconds_until_next_run() -> float:
    '''
    :return: quanti secondi mancano alla prossima raccolta (oggi alle 22:30, oppure domani se è già passata)
    '''
    now = datetime.now(TIMEZONE)
    next_run = now.replace(hour=COLLECTION_HOUR, minute=COLLECTION_MINUTE, second=0, microsecond=0)
    if next_run <= now:
        next_run = next_run + timedelta(days=1)
    return (next_run - now).total_seconds()
 
 
def collection_loop() -> None:
    '''
    Gira per sempre: una raccolta subito all'avvio (recupera i giorni persi), poi una ogni sera.
    '''
    while True:
        try:
            collect_all()
        except Exception as e:
            logger.error(f"collection stopped by an error: {e}")
        wait = seconds_until_next_run()
        logger.info(f"next collection in {wait / 3600:.1f} hours")
        sleep(wait)
 
 
def start_collector() -> None:
    thread = threading.Thread(target=collection_loop, daemon=True)
    thread.start()