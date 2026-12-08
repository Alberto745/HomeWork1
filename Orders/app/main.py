from fastapi import FastAPI, Depends, Header
from sqlalchemy.orm import Session
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from db import Base, engine, get_session
from schemas import OrderOut, OrderIn
from models import Order
from portfolio import Make_order
#from market_data import retrieve_title_data commentata poiché inutilizzabile senza una route corretta per gli ordini di market-data

app = FastAPI(title="orders")
Base.metadata.create_all(engine)

def find_by_idempotency_key(idempotency_key:str | None, session: Session):
    if idempotency_key is None:
        return None
    return session.scalars(select(Order).where(Order.request_key == idempotency_key)).first()

@app.post("/orders", response_model= OrderOut, status_code=201)
def make_order(data: OrderIn, session: Session = Depends(get_session()), idempotency_key: str |None = Header(default=None)):
    '''

    :param data: L'ordine da eseguire passato come body della request
    :param session: sessione per l'interazione con il database degli ordini
    :return: il risultato dell'operazione in termini di eccezioni o response
    '''
    #Contact market-data
    #response = retrieve_title_data(data.symbol)
    #if response is None:
        #raise HTTPExeption(status_code=404, detail = "Price not found")
    #estrarre dalla response prezzo e data di registrazione del prezzo
    price = 0 #Temporary

    #Prima di contattare il portfolio verifico che non sia già stato effettuato lo stesso ordine (at most once)
    #verificare l'utilità del controllo dopo aver implementato il gRPC
    already_executed = find_by_idempotency_key(idempotency_key, session)
    if already_executed is not None:
        return already_executed
    session.close() #resetta la sessione per i successivi utilizzi puliti
    #Contact portfolio
    response = Make_order(data, price)
    #Add to own database
    if response is not None:
        session.add(Order(**data.model_dump(), request_key=idempotency_key))
        session.commit()
    #return to client, get parameters from the response
    pass

@app.get("/orders", response_model=list[OrderOut])
def list_orders(data:str | None, session : Session = Depends(get_session())):
    '''

    :param data: Un utente di cui si vuole recuperare tutti gli ordini (facoltativo, se non inserito nel body recupera tutti gli ordini)
    :param session: la sessione per l'interazione con il database degli ordini
    :return: lista degli ordini
    '''
    if data is None:
        return session.scalars(select(Order).order_by(Order.id)).all()
    else:
        #data should be a User
        return session.scalars(select(Order).where(Order.user==data).order_by(Order.id)).all() #Not sure if .all() is useful here
