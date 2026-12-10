from gRPC import grpc_order_service_pb2, grpc_order_service_pb2_grpc
from db import LocalSession
from models import ReceivedOrder, Portfolio
from sqlalchemy.orm import Session
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError


def find_order_by_idempotency_key(idempotency_key:str | None, session: Session):
    if not idempotency_key:
        return None
    return session.get(ReceivedOrder, idempotency_key)

def make_order(order:grpc_order_service_pb2.Order)-> grpc_order_service_pb2.OrderConfirmation:
    '''

    :param order: l'ordine da eseguire
    :return: Un oggetto che indica se l'ordine è stato eseguito o meno e, nel caso in cui non sia stato eseguito, il perché
    '''

    #Controlli per verificare la validità dell'ordine, impediscano che vengano elaborati inutilmente ordini malformati
    if order.quantity<=0:
        return grpc_order_service_pb2.OrderConfirmation(user=order.user, symbol=order.symbol,
                                                        quantity=order.quantity, operation=order.operation,
                                                        executed=False, reason=f"Quantity<=0: {order.quantity}")
    if order.operation.lower() not in ("buy", "sell"):
        return grpc_order_service_pb2.OrderConfirmation(user=order.user, symbol=order.symbol,
                                                        quantity=order.quantity, operation=order.operation,
                                                        executed=False, reason=f"Invalid operation{order.operation}")
    if order.price<0:
        return grpc_order_service_pb2.OrderConfirmation(user=order.user, symbol=order.symbol,
                                                        quantity=order.quantity, operation=order.operation,
                                                        executed=False, reason=f"Price<0: {order.price}")
    if not order.idempotency_key:
        return grpc_order_service_pb2.OrderConfirmation(user=order.user, symbol=order.symbol,
                                                        quantity=order.quantity, operation=order.operation,
                                                        executed=False, reason="Bad Request, idempotency key empty")
    with LocalSession() as session:
        #Controllo per l'idempotenza delle operazioni e per la semantica at-most-once
        #Se lo stesso ordine (identificato con la idempotency_key) è già stato elaborato si ritorna il risultato di tale elaborazione
        done= find_order_by_idempotency_key(order.idempotency_key, session)
        if done is not None:
            return grpc_order_service_pb2.OrderConfirmation(user=order.user,symbol=order.symbol,quantity=order.quantity,operation=order.operation, executed=done.executed, reason=done.reason)
        try:
            portfolio: Portfolio=session.scalars(select(Portfolio).where(Portfolio.user==order.user)).first()
            if portfolio is None:
                return grpc_order_service_pb2.OrderConfirmation(user=order.user, symbol=order.symbol,
                                                                quantity=order.quantity, operation=order.operation,
                                                                executed=False, reason=f"{order.user} has no portfolio")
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
                    try:
                        #Si salvano sul DB sia il record dell'esecuzione di quest'ordine sia gli effetti sul portfolio dell'esecuzione
                        #dell'ordine stesso in un'unica transazione
                        session.commit()
                        return grpc_order_service_pb2.OrderConfirmation(user=order.user, symbol=order.symbol,quantity=order.quantity, operation=order.operation,executed=received_order.executed, reason=received_order.reason)
                    except IntegrityError:
                        session.rollback()
                        done = find_order_by_idempotency_key(order.idempotency_key,session)
                        return grpc_order_service_pb2.OrderConfirmation(user=order.user, symbol=order.symbol,quantity=order.quantity, operation=order.operation,executed=done.executed, reason=done.reason)
                else:
                    #Caso in cui non si hanno sufficienti fondi per l'acquisto
                    received_order.executed = False
                    received_order.reason = f"Insufficient cash: {portfolio.cash}"
                    session.add(received_order)
                    try:
                        session.commit()
                        return grpc_order_service_pb2.OrderConfirmation(user=order.user, symbol=order.symbol,
                                                                        quantity=order.quantity, operation=order.operation,
                                                                        executed=received_order.executed, reason=received_order.reason)
                    except IntegrityError:
                        session.rollback()
                        done = find_order_by_idempotency_key(order.idempotency_key, session)
                        return grpc_order_service_pb2.OrderConfirmation(user=order.user, symbol=order.symbol,quantity=order.quantity, operation=order.operation,executed=done.executed, reason=done.reason)
            #Controlli per l'operazione di vendita
            if order.operation.lower() == "sell":
                total_earned=order.quantity * order.price
                if portfolio.symbols.get(order.symbol,0)>=order.quantity:
                    portfolio.symbols[order.symbol]-=order.quantity
                    portfolio.cash+=total_earned
                    if portfolio.symbols[order.symbol] == 0:
                        portfolio.symbols.pop(order.symbol)
                    received_order.executed=True
                    received_order.reason=""
                    session.add(received_order)
                    try:
                        #Si salvano sul DB sia il record dell'esecuzione di quest'ordine sia gli effetti sul portfolio dell'esecuzione
                        #dell'ordine stesso in un'unica transazione
                        session.commit()
                        return grpc_order_service_pb2.OrderConfirmation(user=order.user, symbol=order.symbol,
                                                                        quantity=order.quantity, operation=order.operation,
                                                                        executed=received_order.executed, reason=received_order.reason)
                    except IntegrityError:
                        session.rollback()
                        done = find_order_by_idempotency_key(order.idempotency_key, session)
                        return grpc_order_service_pb2.OrderConfirmation(user=order.user, symbol=order.symbol,quantity=order.quantity, operation=order.operation,executed=done.executed, reason=done.reason)
                else:
                    #Caso in cui non si possiedono abbastanza quote per effettuale la vendita
                    received_order.executed = False
                    received_order.reason = f"Not enough stocks of {order.symbol}, owned: {portfolio.symbols.get(order.symbol,0)}"
                    session.add(received_order)
                    try:
                        session.commit()
                        return grpc_order_service_pb2.OrderConfirmation(user=order.user, symbol=order.symbol,
                                                                        quantity=order.quantity, operation=order.operation,
                                                                        executed=received_order.executed, reason=received_order.reason)
                    except IntegrityError:
                        session.rollback()
                        done = find_order_by_idempotency_key(order.idempotency_key, session)
                        return grpc_order_service_pb2.OrderConfirmation(user=order.user, symbol=order.symbol,quantity=order.quantity, operation=order.operation,executed=done.executed, reason=done.reason)
        except Exception as e:
            session.rollback()
            return grpc_order_service_pb2.OrderConfirmation(user=order.user,symbol=order.symbol,quantity=order.quantity,operation=order.operation, executed=False, reason=f"Failed to execute due to exception: {e}")

class OrderServicer(grpc_order_service_pb2_grpc.Make_orderServicer):
    ''' Provides methods that implement functionality of the Order Service'''
    def SendOrder(self, request, context):
        response = make_order(request)
        return response

