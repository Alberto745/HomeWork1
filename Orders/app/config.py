import os
'''URLS'''
ORDERS_DATABASE_URL = os.environ.get("ORDERS_DATABASE_URL", "postgresql+psycopg://orders:orders@localhost:5433/orders")
MARKET_DATA_PORT = os.environ.get("MARKET_DATA_PORT", "8003")
PORTFOLIO_GRPC_PORT = os.environ.get("PORTFOLIO_GRPC_PORT", "50051")
ORDERS_PORT = os.environ.get("ORDERS_PORT","8001")
MARKET_DATA_URL = os.environ.get("MARKET_DATA_URL", f"http://127.0.0.1:{MARKET_DATA_PORT}")
PORTFOLIO_GRPC_URL = os.environ.get("PORTFOLIO_GRPC_URL", f"http://127.0.0.1:{PORTFOLIO_GRPC_PORT}")

'''RETRIES VALUES'''
#Approssimativi, da calcolare meglio.
MARKET_DATA_ATTEMPTS = os.environ.get("MARKET_DATA_ATTEMPTS", 3)
MARKET_DATA_TIMEOUT = os.environ.get("MARKET_DATA_TIMEOUT", 2)
MARKET_DATA_PAUSE = os.environ.get("MARKET_DATA_PAUSE", 0.5)

PORTFOLIO_ATTEMPTS = os.environ.get("PORTFOLIO_ATTEMPTS", 3)
PORTFOLIO_TIMEOUT = os.environ.get("PORTFOLIO_TIMEOUT", 2)
PORTFOLIO_PAUSE = os.environ.get("PORTFOLIO_PAUSE", 0.5)