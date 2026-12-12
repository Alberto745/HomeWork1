import uuid

from app.gRPC import grpc_order_service_pb2, grpc_order_service_pb2_grpc
from app.db import LocalSession
from app.models import ReceivedOrder, Portfolio
from sqlalchemy.orm import Session
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from concurrent import futures
import grpc
from app.config import PORTFOLIO_GRPC_PORT
from app.logger import logger

def find_order_by_idempotency_key(idempotency_key:str | None, session: Session):
    if not idempotency_key:
        return None
    return session.get(ReceivedOrder, idempotency_key)

def make_order(order:grpc_order_service_pb2.Order)-> grpc_order_service_pb2.OrderConfirmation:
    '''

    :param order: l'ordine da eseguire
    :return: Un oggetto che indica se l'ordine è stato eseguito o meno e, nel caso in cui non sia stato eseguito, il perché
    '''
    logger.info(
        f"[{order.idempotency_key}] gRPC SendOrder user={order.user} symbol={order.symbol} op={order.operation} qty={order.quantity} key={order.idempotency_key}")
    order_confirmation = grpc_order_service_pb2.OrderConfirmation(user=order.user, symbol=order.symbol,
                                                        quantity=order.quantity, operation=order.operation,executed=False,reason="")
    #Controlli per verificare la validità dell'ordine, impediscano che vengano elaborati inutilmente ordini malformati
    if order.quantity<=0:
        order_confirmation.executed = False
        order_confirmation.reason=f"Quantity<=0: {order.quantity}"
        logger.warning(f"[{order.idempotency_key}] Order quantity less than 0: {order.quantity}")
        return order_confirmation
    if order.operation.lower() not in ("buy", "sell"):
        order_confirmation.executed = False
        order_confirmation.reason=f"Invalid operation{order.operation}"
        logger.warning(f"[{order.idempotency_key}] Order operation invalid: {order.operation}")
        return order_confirmation
    if order.price<0:
        order_confirmation.executed = False
        order_confirmation.reason = f"Price<0:{order.price}"
        logger.warning(f"[{order.idempotency_key}] Order price less than 0: {order.price}")
        return order_confirmation
    if not order.idempotency_key:
        order_confirmation.executed = False
        order_confirmation.reason = "Bad Request, idempotency key empty"
        logger.warning(f"[{uuid.uuid4()}]Idempotency Key was empty, inserted uuid4 for logging")
        return order_confirmation
    with LocalSession() as session:
        #Controllo per l'idempotenza delle operazioni e per la semantica at-most-once
        #Se lo stesso ordine (identificato con la idempotency_key) è già stato elaborato si ritorna il risultato di tale elaborazione
        with session.begin():
            done= find_order_by_idempotency_key(order.idempotency_key, session)
            if done is not None:
                order_confirmation.executed=done.executed
                order_confirmation.reason = done.reason or ""
                logger.info(f"[{order.idempotency_key}] Idempotency hit in ReceivedOrder executed={done.executed}")
                return order_confirmation

            try:
                portfolio: Portfolio=session.scalars(select(Portfolio).where(Portfolio.user==order.user)).first()
                if portfolio is None:
                    order_confirmation.executed=False
                    order_confirmation.reason = f"{order.user} has no portfolio"
                    logger.warning(f"[{order.idempotency_key}] Order cannot be executed for user {order.user}, no portfolio found")
                    return order_confirmation
                received_order= ReceivedOrder(idempotency_key=order.idempotency_key)
                #Operazioni da effettuare se si intende acquistare

                if order.operation.lower() == "buy":
                    total_cost= order.quantity * order.price
                    #Controllo sulla sufficienza del cash per l'acquisto
                    if portfolio.cash >= total_cost:
                        portfolio.cash -= total_cost
                        portfolio.symbols[order.symbol]= portfolio.symbols.get(order.symbol,0) + order.quantity
                        received_order.executed=True
                        received_order.reason=""
                        session.add(received_order)
                    else:
                        #Caso in cui non si hanno sufficienti fondi per l'acquisto
                        received_order.executed = False
                        received_order.reason = f"Insufficient cash: {portfolio.cash}"
                        session.add(received_order)
                #Controlli per l'operazione di vendita
                elif order.operation.lower() == "sell":
                    total_earned=order.quantity * order.price
                    if portfolio.symbols.get(order.symbol,0)>=order.quantity:
                        portfolio.symbols[order.symbol]-=order.quantity
                        portfolio.cash+=total_earned
                        if portfolio.symbols[order.symbol] == 0:
                            portfolio.symbols.pop(order.symbol)
                        received_order.executed=True
                        received_order.reason=""
                        session.add(received_order)
                    else:
                        #Caso in cui non si possiedono abbastanza quote per effettuale la vendita
                        received_order.executed = False
                        received_order.reason = f"Not enough stocks of {order.symbol}, owned: {portfolio.symbols.get(order.symbol,0)}"
                        session.add(received_order)
                try:
                    session.commit()
                    logger.info( f"[{order.idempotency_key}] Portfolio updated executed={received_order.executed} reason='{received_order.reason}'")
                    order_confirmation.executed=received_order.executed
                    order_confirmation.reason=received_order.reason
                    return order_confirmation
                except IntegrityError:
                    session.rollback()
                    logger.warning(
                        f"[{order.idempotency_key}] idempotency hit for order from {order.user}, retrieving order")
                    done = find_order_by_idempotency_key(order.idempotency_key, session)
                    if done is not None:
                        order_confirmation.executed = done.executed
                        order_confirmation.reason = done.reason or ""
                        return order_confirmation
                    logger.error(
                        f"[{order.idempotency_key}] found no order after idempotency hit for order from {order.user}, aborting")
                    raise
            except Exception as e:
                session.rollback()
                order_confirmation.executed=False
                order_confirmation.reason=f"Failed to execute due to exception: {e}"
                logger.error(f"[{order.idempotency_key}] Exception during SendOrder: {e}")
                return order_confirmation
class OrderServicer(grpc_order_service_pb2_grpc.Make_orderServicer):
    ''' Provides methods that implement functionality of the Order Service'''
    def SendOrder(self, request, context):
        response = make_order(request)
        return response


def serve():
    '''
    Fa girare il server e ascolta le richieste in arrivo
    La porta è in config.py
    '''
    #Create a gRPC server
    server= grpc.server(futures.ThreadPoolExecutor(max_workers=10)) #Da valutare quanti worker

    #registra l'implementazine del servizio
    grpc_order_service_pb2_grpc.add_Make_orderServicer_to_server(OrderServicer(), server)

    port = PORTFOLIO_GRPC_PORT
    server.add_insecure_port(f"[::]:{port}")
    logger.info("Starting gRPC server")
    server.start()
    return server


