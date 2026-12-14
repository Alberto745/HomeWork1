import uuid
from fastapi import FastAPI, Depends, Header, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from app.db import Base, engine, get_session
from app.schemas import OrderOut, OrderIn,LastPriceOut
from app.models import Order
from app.portfolio import Make_order
from app.market_data import retrieve_title_price
from app.logger import logger

app = FastAPI(title="orders")
Base.metadata.create_all(engine)

def find_by_idempotency_key(idempotency_key:str | None, session: Session):
    logger.info(f"[{idempotency_key}] checking for orders existence with same idempotency key: {idempotency_key}")
    if not idempotency_key:
        return None
    return session.scalars(select(Order).where(Order.request_key == idempotency_key)).first()

@app.get("/health", status_code=200)
def health():
    return {"status": "ok"}

@app.post("/orders", response_model= OrderOut, status_code=201)
def make_order(data: OrderIn, session: Session = Depends(get_session), idempotency_key: str = Header(default="")):
    '''

    :param data: L'ordine da eseguire passato come body della request
    :param session: sessione per l'interazione con il database degli ordini
    :return: il risultato dell'operazione in termini di eccezioni o response
    '''
    request_id= idempotency_key or str(uuid.uuid4())
    logger.info(f"[{request_id}] POST /orders user= {data.user} symbol={data.symbol}"
                f"op= {data.operation} qty={data.quantity} key={idempotency_key}")
    if not idempotency_key:
        logger.warning(f"[{request_id}] Missing idempotency_key")
        raise HTTPException(status_code=400, detail="Bad Request, idempotency key empty")
    #Prima di contattare il portfolio verifico che non sia già stato effettuato lo stesso ordine (at most once)
    already_executed = find_by_idempotency_key(idempotency_key, session)
    if already_executed is not None:
        logger.info(f"[{idempotency_key}] Duplicate order hit id={already_executed.id}")
        return already_executed
    session.close()

    #Contact market-data
    price_info:LastPriceOut = retrieve_title_price(data.symbol, idempotency_key)
    if price_info is None:
        logger.warning(f"[{idempotency_key}] symbol not found={data.symbol}")
        raise HTTPException(status_code=404, detail="Symbol not found")
    if price_info.close is None:
        logger.warning(f"[{idempotency_key}] Price unavailable for symbol={data.symbol}")
        raise HTTPException(status_code=404, detail = "Price not found")
    if price_info.stale:
        logger.warning(f"[{idempotency_key}] Price stale for symbol={data.symbol}")
        raise HTTPException(status_code=422, detail = "Price for this symbol is stale")


    #Contact portfolio
    response = Make_order(data, price_info.close, idempotency_key)

    #Add to own database

    if response is None:
        logger.error(f"[{idempotency_key}] Portfolio service unreachable")
        raise HTTPException(status_code=503, detail= "Could not reach Portfolio service")
    order = Order(user=response.user, symbol=response.symbol, operation=response.operation,quantity=response.quantity, price=price_info.close, date=price_info.day, executed=response.executed, reason=response.reason, request_key=idempotency_key)
    session.add(order)
    try:
        session.commit()
        logger.info(f"[{idempotency_key}] Order saved id={order.id} executed={order.executed} reason='{order.reason}'")
        return order
    except IntegrityError:
        session.rollback()
        logger.warning(f"[{idempotency_key}] IntegrityError on key={idempotency_key}, returning existing order")
        order = find_by_idempotency_key(idempotency_key=idempotency_key, session=session)
    if order is not None:
        return order
    logger.error(f"[{idempotency_key}] found no existing order after IntegrityError")
    raise

@app.get("/orders", response_model=list[OrderOut])
def list_orders(data: str | None = None, session: Session = Depends(get_session)):
    '''

    :param data: Un utente di cui si vuole recuperare tutti gli ordini (facoltativo, se non inserito nel body recupera tutti gli ordini)
    :param session: la sessione per l'interazione con il database degli ordini
    :return: lista degli ordini
    '''
    if data is None:
        logger.info(f"Listed every order")
        return session.scalars(select(Order).order_by(Order.id)).all()
    else:
        logger.info(f"Listed every {data}'s order")
        return session.scalars(select(Order).where(Order.user==data).order_by(Order.id)).all() #Not sure if .all() is useful here

@app.get("/orders/{id}", response_model=OrderOut)
def get_order(id:int, session:Session = Depends(get_session)):
    order = session.get(Order, id)
    if order is not None:
        logger.info(f"Retrieved order with id: {id}")
        return order
    logger.warning(f"Found no order with id: {id}")
    raise HTTPException(status_code=404, detail="Order not found")