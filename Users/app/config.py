import os

'''PORTFOLIO (per cancellare il portafoglio quando si cancella un utente)'''
PORTFOLIO_URL = os.environ.get("PORTFOLIO_URL", "http://localhost:8004")
PORTFOLIO_TIMEOUT = float(os.environ.get("PORTFOLIO_TIMEOUT", "2"))
PORTFOLIO_ATTEMPTS = int(os.environ.get("PORTFOLIO_ATTEMPTS", "3"))
PORTFOLIO_PAUSE = float(os.environ.get("PORTFOLIO_PAUSE", "0.5"))
