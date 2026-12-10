from gRPC import grpc_order_service_pb2, grpc_order_service_pb2_grpc


def make_order(order:grpc_order_service_pb2.Order)-> grpc_order_service_pb2.OrderConfirmation:
    #Non posso accedere direttamente al database, il server gRPC deve girare su un container proprio.
    try:
        pass
    except:
        return grpc_order_service_pb2.OrderConfirmation(user=order.user,symbol=order.symbol,quantity=order.quantity,operation=order.operation, executed=False, reason="Failed to execute")

class OrderServicer(grpc_order_service_pb2_grpc.Make_orderServicer):
    ''' Provides methods that implement functionality of the Order Service'''
    def SendOrder(self, request, context):
        response = make_order(request)
        return response

