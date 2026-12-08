import os
'''URLS'''
PORTFOLIO_DATABASE_URL = os.environ.get("PORTFOLIO_DATABASE_URL", "sqlite:///./portfolio.db")
PORTFOLIO_PORT = os.environ.get("PORTFOLIO_PORT", "8002")
PORTFOLIO_URL = os.environ.get("PORTFOLIO_URL", f"http://127.0.0.1:{PORTFOLIO_PORT}")

'''RETRIES VALUES'''
