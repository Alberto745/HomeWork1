#La comunicazione tra PORTFOLIO e ORDERS deve avvenire attraverso gRPC, da implementare successivamente
from app.gRPC.grpc_order_service_pb2_grpc import Make_orderStub
from app.gRPC.grpc_order_service_pb2 import Order
from app.schemas import OrderIn
import grpc
from app.logger import logger
from app.config import PORTFOLIO_GRPC_URL

'''
#Può andare bene se ho già gestito l'idempotenza a livello database?
resisterebbe a riavvii temporanei di portfolio.
service_config = """{
    "methodConfig": [{
        "name": [{"service": "UserService"}],
        "retryPolicy": {
            "maxAttempts": 3,
            "initialBackoff": "0.5s",
            "maxBackoff": "3s",
            "backoffMultiplier": 2,
            "retryableStatusCodes": ["UNAVAILABLE"]
        },
        "timeout": "5s"
    }]
}"""
'''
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
            logger.info(f"key= [{idempotency_key}] Calling Portfolio gRPC SendOrder")
            response = stub.SendOrder(Order(user=data.user, symbol=data.symbol, quantity=data.quantity, operation=data.operation, price=price, idempotency_key=idempotency_key))
            logger.info(f"[{idempotency_key}] Portfolio response executed={response.executed} reason='{response.reason}'")
        except grpc.RpcError as e:
            logger.error(f"[{idempotency_key}] gRPC error calling Portfolio: {e.code()} - {e.details()}")
            return None
        return response
