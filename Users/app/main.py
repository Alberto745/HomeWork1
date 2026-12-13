import time
import uuid
from datetime import datetime

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from pydantic import BaseModel
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import Base, engine, get_session
from app.logger import logger
from app.models import User
from app.portfolio import delete_portfolio

Base.metadata.create_all(engine)

app = FastAPI(title="users")


@app.middleware("http")
async def log_requests(request: Request, call_next):
    '''
    Gira intorno a ogni richiesta: legge (o crea) il request id, misura il tempo
    e scrive una riga di log con metodo, percorso ed esito.
    '''
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    request.state.request_id = request_id
    start = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - start) * 1000
    logger.info(f"[{request_id}] {request.method} {request.url.path} -> {response.status_code} ({elapsed_ms:.0f} ms)")
    response.headers["X-Request-ID"] = request_id
    return response


class UserIn(BaseModel):
    email: str
    name: str


class UserOut(UserIn):
    created_at: datetime


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/users", response_model=UserOut, status_code=201)
def register(data: UserIn, response: Response, session: Session = Depends(get_session)):
    user = session.get(User, data.email)
    if user is not None:
        logger.info(f"user already registered: {data.email}")
        response.status_code = 200
        return user
    user = User(**data.model_dump())
    session.add(user)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        logger.info(f"user registered at the same time by another request: {data.email}")
        response.status_code = 200
        return session.get(User, data.email)
    logger.info(f"user registered: {data.email}")
    return user


@app.get("/users/{email}", response_model=UserOut)
def get_user(email: str, session: Session = Depends(get_session)):
    user = session.get(User, email)
    if user is None:
        raise HTTPException(status_code=404, detail="utente non trovato")
    return user


@app.delete("/users/{email}", status_code=204)
def delete_user(email: str, request: Request, session: Session = Depends(get_session)):
    '''
    Cancella prima il portafoglio (in portfolio) e solo dopo l'utente.
    Se portfolio non risponde, l'utente NON viene cancellato e si risponde 503: il client può ritentare,
    perché entrambe le cancellazioni sono idempotenti.
    '''
    request_id = request.state.request_id
    if not delete_portfolio(email, request_id):
        logger.error(f"[{request_id}] portfolio not reachable, user {email} not deleted")
        raise HTTPException(status_code=503, detail="portfolio non raggiungibile, utente non cancellato: riprova")
    user = session.get(User, email)
    if user is not None:
        session.delete(user)
        session.commit()
        logger.info(f"[{request_id}] user and portfolio deleted: {email}")
    else:
        logger.info(f"[{request_id}] delete of a user that does not exist (already deleted?): {email}")
