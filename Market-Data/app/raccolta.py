import threading
from datetime import datetime, timedelta
from time import sleep
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.config import COLLECTION_HOUR, COLLECTION_MINUTE, COLLECTION_PERIOD, COLLECTION_TIMEZONE
from app.db import SessionLocal
from app.fonte import download_prices, save_prices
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
        for symbol in symbols:
            try:
                rows = download_prices(symbol, COLLECTION_PERIOD)
                save_prices(session, rows)
                symbols_ok += 1
            except IntegrityError:
                session.rollback()
                symbols_ok += 1
            except Exception:
                session.rollback()
                symbols_failed += 1
        run = CollectionRun(
            started_at=started_at,
            finished_at=datetime.now(TIMEZONE),
            symbols_ok=symbols_ok,
            symbols_failed=symbols_failed,
        )
        session.add(run)
        session.commit()
        session.refresh(run)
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
        except Exception:
            pass
        sleep(seconds_until_next_run())


def start_collector() -> None:
    thread = threading.Thread(target=collection_loop, daemon=True)
    thread.start()