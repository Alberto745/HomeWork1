from gRPC import grpc_order_service_pb2, grpc_order_service_pb2_grpc


def make_order():
    pass

class OrderServicer(grpc_order_service_pb2_grpc.Make_orderServicer):
    ''' Provides methods that implement functionality of the Order Service'''
    def SendOrder(self, request, context):
        order= make_order()
        if order is not None:
            return order
        return None

