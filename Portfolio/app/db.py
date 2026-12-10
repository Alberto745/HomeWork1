from sqlalchemy.orm import DeclarativeBase, sessionmaker, Session
from sqlalchemy import create_engine
from config import PORTFOLIO_DATABASE_URL
class Base(DeclarativeBase):
    pass


engine = create_engine(PORTFOLIO_DATABASE_URL)
LocalSession = sessionmaker(engine)

def get_session():
    with LocalSession() as session:
        yield session