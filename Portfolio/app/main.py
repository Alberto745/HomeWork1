from fastapi import FastAPI, HTTPException, Depends
from sqlalchemy.orm import Session
from db import engine, get_session, Base
from schemas import PortfolioIn, PortfolioOut
from models import Portfolio
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from users import check_user_exists
from logger import logger

app = FastAPI("portfolio")
Base.metadata.create_all(engine)

def find_by_user(user:str, session:Session) -> Portfolio | None:
    if user is None:
        return None
    return session.scalars(select(Portfolio).where(Portfolio.user==user)).first()

@app.post("/portfolio", response_model=PortfolioOut, status_code = 201)
def create_portfolio(data:PortfolioIn, session : Session = Depends(get_session)):
    #No idempotency key, this is an idempotent operation, the user can only have one portfolio
    #the database checks the uniqness of the portfolio
    if not check_user_exists(data.user):
        raise HTTPException(status_code=404, detail="User not found")
    portfolio = Portfolio(**data.model_dump(), cash=10000, symbols={})
    session.add(portfolio)
    try:
        session.commit()
    except IntegrityError: #unique constraint reports user already has a portfolio
        session.rollback()
        portfolio = find_by_user(data.user, session)
        return portfolio
    return portfolio

@app.get("/portfolio/{user}", response_model=PortfolioOut, status_code=200)
def get_portfolio(user:str, session:Session = Depends(get_session)):
    portfolio = find_by_user(user, session)
    if portfolio is None:
        raise HTTPException(status_code=404, detail="No portfolio for this user")
    return portfolio


