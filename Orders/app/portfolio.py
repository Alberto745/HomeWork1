#La comunicazione tra PORTFOLIO e ORDERS deve avvenire attraverso gRPC, da implementare successivamente
from Portfolio.app.gRPC.grpc_order_service_pb2_grpc import Make_orderStub
from Portfolio.app.gRPC.grpc_order_service_pb2 import Order
from schemas import OrderIn
import grpc

from config import PORTFOLIO_GRPC_URL


#Configured to be at most once
service_config = """{
        "methodConfig": [{
            "name": [{"service": "Make_order", "method": "SendOrder"}],
            "timeout": "5s"
        }]
    }"""

options= [('grpc.service_config', service_config)]

def Make_order(data:OrderIn, price:float, idempotency_key:str|None):
    with grpc.insecure_channel(PORTFOLIO_GRPC_URL, options=options) as channel:
        try:
            stub = Make_orderStub(channel)
            response = stub.SendOrder(Order(user=data.user, symbol=data.symbol, quantity=data.quantity, operation=data.operation, price=price, idempotency_key=idempotency_key))
        except grpc.RpcError:
            channel.close()
            return None #Da cambiare il valore di ritorno del gRPC, la conferma deve dire se è andato tutto ok
        channel.close()
        return response
