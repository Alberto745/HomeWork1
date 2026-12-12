from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy import create_engine
from app.config import PORTFOLIO_DATABASE_URL
class Base(DeclarativeBase):
    pass


engine = create_engine(PORTFOLIO_DATABASE_URL)
LocalSession = sessionmaker(engine)

def get_session():
    with LocalSession() as session:
        yield session