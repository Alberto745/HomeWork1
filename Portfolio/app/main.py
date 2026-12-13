import uuid

from fastapi import FastAPI, HTTPException, Depends, Header
from sqlalchemy.orm import Session
from app.db import engine, get_session, Base
from app.schemas import PortfolioIn, PortfolioOut
from app.models import Portfolio
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from app.users import check_user_exists
from app.logger import logger
from contextlib import asynccontextmanager
from app.grpc_portfolio_server import serve


@asynccontextmanager
async def lifespan(app: FastAPI):
    grpc_server = serve()
    yield
    grpc_server.stop(grace=5)



app = FastAPI(title="portfolio", lifespan=lifespan)
Base.metadata.create_all(engine)

def find_by_user(user:str, session:Session) -> Portfolio | None:
    if user is None:
        return None
    return session.scalars(select(Portfolio).where(Portfolio.user==user)).first()

@app.get("/health", status_code=200)
def health():
    return {"status": "ok"}

@app.post("/portfolio", response_model=PortfolioOut, status_code = 201)
def create_portfolio(data:PortfolioIn, session : Session = Depends(get_session), idempotency_key: str = Header(default="")):
    #this is an idempotent operation, the user can only have one portfolio
    #the database checks the uniqness of the portfolio
    #idempotency_key is only for logging
    if not idempotency_key:
        idempotency_key=uuid.uuid4()
    if not check_user_exists(data.user, idempotency_key):
        logger.error(f"[{idempotency_key}] found no existing user as {data.user}")
        raise HTTPException(status_code=404, detail="User not found")
    portfolio = Portfolio(**data.model_dump(), cash=10000, symbols={})
    session.add(portfolio)
    try:
        logger.info(f"[{idempotency_key}] Creating portfolio for: {data.user}")
        session.commit()
    except IntegrityError: #unique constraint reports user already has a portfolio
        logger.warning(f"[{idempotency_key}] found existing portfolio for: {data.user}, retrieving it")
        session.rollback()
        portfolio = find_by_user(data.user, session)
        if portfolio is not None:
            return portfolio
        logger.error(f"[{idempotency_key}] found no existing portfolio after IntegrityError")
        raise

    logger.info(f"[{idempotency_key}] Created portfolio for: {data.user}")
    return portfolio

@app.get("/portfolio/{user}", response_model=PortfolioOut, status_code=200)
def get_portfolio(user:str, session:Session = Depends(get_session)):
    portfolio = find_by_user(user, session)
    logger.info(f"Retrieving portfolio for {user}")
    if portfolio is None:
        logger.warning(f"Found no portfolio for {user}")
        raise HTTPException(status_code=404, detail="No portfolio for this user")
    return portfolio

@app.delete("/portfolio/{user}", status_code=204)
def delete_portfolio(user:str, session:Session = Depends(get_session)):
    portfolio= find_by_user(user, session)
    logger.info(f"Retrieving portfolio for {user}")
    if portfolio is None:
        logger.warning(f"Found no portfolio for {user} to delete")
        raise HTTPException(status_code=404, detail="No portfolio to delete for this user")
    session.delete(portfolio)
    logger.info(f"Deleted {user}'s portfolio")
    session.commit()
    return


