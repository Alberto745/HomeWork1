import datetime

from fastapi import FastAPI, Depends, Header, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from db import Base, engine, get_session
from schemas import OrderOut, OrderIn,LastPriceOut
from models import Order
from portfolio import Make_order
from market_data import retrieve_title_price

app = FastAPI(title="orders")
Base.metadata.create_all(engine)

def find_by_idempotency_key(idempotency_key:str | None, session: Session):
    if not idempotency_key:
        return None
    return session.scalars(select(Order).where(Order.request_key == idempotency_key)).first()

@app.post("/orders", response_model= OrderOut, status_code=201)
def make_order(data: OrderIn, session: Session = Depends(get_session), idempotency_key: str = Header(default="")):
    '''

    :param data: L'ordine da eseguire passato come body della request
    :param session: sessione per l'interazione con il database degli ordini
    :return: il risultato dell'operazione in termini di eccezioni o response
    '''

    if not idempotency_key:
        raise HTTPException(status_code=400, detail="Bad Request, idempotency key empty")
    #Prima di contattare il portfolio verifico che non sia già stato effettuato lo stesso ordine (at most once)
    already_executed = find_by_idempotency_key(idempotency_key, session)
    if already_executed is not None:
        return already_executed
    session.close()

    #Contact market-data
    price_info:LastPriceOut = retrieve_title_price(data.symbol)
    if price_info is None:
        raise HTTPException(status_code=404, detail="Price not found")
    if price_info.close is None:
        raise HTTPException(status_code=404, detail = "Price not found")
    if price_info.stale:
        raise HTTPException(status_code=422, detail = "Price for this symbol is invalid")


    #Contact portfolio
    response = Make_order(data, price_info.close, idempotency_key)

    #Add to own database

    #Should change Response in .proto file in order to make it easy to understand if it was executed or not
    #the check on "response is not None" is temporary, we have to change the Confirmation fro gRPC
    if response is None:
        raise HTTPException(status_code=503, detail= "Could not reach Portfolio service")
    if response.executed:
        order = Order(**data.model_dump(), price=price_info.close, date=price_info.day, executed=True, request_key=idempotency_key)
        session.add(order)
        try:
            session.commit()
            return order
        except IntegrityError:
            session.rollback()
            order = find_by_idempotency_key(idempotency_key=idempotency_key, session=session)
        return order
    else:
        raise HTTPException(status_code=422, detail=response.reason)


@app.get("/orders", response_model=list[OrderOut])
def list_orders(data: str | None = None, session: Session = Depends(get_session)):
    '''

    :param data: Un utente di cui si vuole recuperare tutti gli ordini (facoltativo, se non inserito nel body recupera tutti gli ordini)
    :param session: la sessione per l'interazione con il database degli ordini
    :return: lista degli ordini
    '''
    if data is None:
        return session.scalars(select(Order).order_by(Order.id)).all()
    else:
        return session.scalars(select(Order).where(Order.user==data).order_by(Order.id)).all() #Not sure if .all() is useful here

@app.get("/orders/{id}", response_model=OrderOut)
def get_order(data:int, session:Session = Depends(get_session)):
    order = session.get(Order, data)
    if order is not None:
        response= OrderOut(id=order.id, price=order.price, date=order.date, executed=order.executed)
        return response
    raise HTTPException(status_code=404, detail="Order not found")