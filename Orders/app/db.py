from sqlalchemy.orm import DeclarativeBase, sessionmaker, Session
from sqlalchemy import create_engine
from app.config import ORDERS_DATABASE_URL

'''
Fornisce il necessario per l'accesso al database del servizio
'''
engine = create_engine(ORDERS_DATABASE_URL)
SessionLocal = sessionmaker(engine)
class Base(DeclarativeBase):
    pass

def get_session():
    with SessionLocal() as session:
        yield session