import os
'''PASSWORDS'''
ORDERS_DATABASE_PASSWORD=os.environ.get("ORDERS_DATABASE_PASSWORD","secret")

'''URLS'''
ORDERS_DATABASE_URL = os.environ.get("ORDERS_DATABASE_URL", f"postgresql+psycopg://orders:{ORDERS_DATABASE_PASSWORD}@localhost:5433/orders")
MARKET_DATA_PORT = os.environ.get("MARKET_DATA_PORT", "8003")
PORTFOLIO_GRPC_PORT = os.environ.get("PORTFOLIO_GRPC_PORT", "50051")
ORDERS_PORT = os.environ.get("ORDERS_PORT","8001")
MARKET_DATA_URL = os.environ.get("MARKET_DATA_URL", f"http://127.0.0.1:{MARKET_DATA_PORT}")
PORTFOLIO_GRPC_URL = os.environ.get("PORTFOLIO_GRPC_URL", f"127.0.0.1:{PORTFOLIO_GRPC_PORT}")

'''RETRIES VALUES'''
#Approssimativi, da calcolare meglio.
MARKET_DATA_ATTEMPTS = int(os.environ.get("MARKET_DATA_ATTEMPTS", 3))
MARKET_DATA_TIMEOUT = float(os.environ.get("MARKET_DATA_TIMEOUT", 2))
MARKET_DATA_PAUSE = float(os.environ.get("MARKET_DATA_PAUSE", 0.5))
