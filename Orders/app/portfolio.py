#La comunicazione tra PORTFOLIO e ORDERS deve avvenire attraverso gRPC, da implementare successivamente
from Portfolio.app.gRPC.grpc_order_service_pb2_grpc import Make_orderStub
from Portfolio.app.gRPC.grpc_order_service_pb2 import Order
from schemas import OrderIn
import grpc

from config import PORTFOLIO_GRPC_URL

channel = grpc.insecure_channel(PORTFOLIO_GRPC_URL)
stub = Make_orderStub(channel)

def Make_order(data:OrderIn, price:float):
    response = stub.SendOrder(Order(data.user, data.symbol, data.quantity, data.operation, price))
    return response