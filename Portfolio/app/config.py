import os
'''PASSWORDS'''
PORTFOLIO_DATABASE_PASSWORD=os.environ.get("PORTFOLIO_DATABASE_PASSWORD", "secret")
'''URLS'''
PORTFOLIO_DATABASE_URL = os.environ.get("PORTFOLIO_DATABASE_URL", f"postgresql+psycopg://portfolio:{PORTFOLIO_DATABASE_PASSWORD}@localhost:5433/portfolio")
PORTFOLIO_PORT = os.environ.get("PORTFOLIO_PORT", "8002")
PORTFOLIO_URL = os.environ.get("PORTFOLIO_URL", f"http://127.0.0.1:{PORTFOLIO_PORT}")
USERS_PORT = os.environ.get("USERS_PORT", "8003")
USERS_URL = os.environ.get("USERS_URL",f"http://127.0.0.1:{USERS_PORT}")
PORTFOLIO_GRPC_PORT = os.environ.get("PORTFOLIO_GRPC_PORT", "50051")

'''RETRIES VALUES'''
#Approssimativi, da calcolare meglio.
USERS_ATTEMPTS = int(os.environ.get("USERS_ATTEMPTS", 3))
USERS_TIMEOUT = float(os.environ.get("USERS_TIMEOUT", 2))
USERS_PAUSE = float(os.environ.get("USERS_PAUSE", 0.5))
