from sqlalchemy.orm import DeclarativeBase, Mapped, MappedColumn
from app.db import Base
from datetime import date

class Order(Base):
    '''
        Modella un ordine nel database
    '''
    __tablename__ = "orders"
    #No unique constraints, multiple orders can be made by the same user
    #on the same simbol with the same operation and quantity.
    id: Mapped[int] = MappedColumn(primary_key=True)
    user: Mapped[str] #da cambiare utilizzando il modello di User
    symbol: Mapped[str]
    operation: Mapped[str] #sell or buy
    quantity: Mapped[int]
    price:Mapped[float]
    date:Mapped[date]
    executed:Mapped[bool]
    reason:Mapped[str]
    #For idempotency and at most once politics
    request_key: Mapped[str | None] = MappedColumn(unique=True)
