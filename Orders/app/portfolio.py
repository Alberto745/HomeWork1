#La comunicazione tra PORTFOLIO e ORDERS deve avvenire attraverso gRPC, da implementare successivamente
from Portfolio.app.gRPC.grpc_order_service_pb2_grpc import Make_orderStub
from Portfolio.app.gRPC.grpc_order_service_pb2 import Order
from schemas import OrderIn
import grpc

from config import PORTFOLIO_GRPC_URL


#Configured to be at most once
service_config = """{
        "methodConfig": [{
            "name": [{"service": "SendOrder"}],
            "timeout": "5s"
        }]
    }"""

options= [('grpc.service_config', service_config)]
channel = grpc.insecure_channel(PORTFOLIO_GRPC_URL, service_config)

def Make_order(data:OrderIn, price:float):
    try:
        stub = Make_orderStub(channel)
        response = stub.SendOrder(Order(data.user, data.symbol, data.quantity, data.operation, price))
    except grpc.RpcError:
        channel.close()
        return None #Da cambiare il valore di ritorno del gRPC, la conferma deve dire se è andato tutto ok
    channel.close()
    return response
