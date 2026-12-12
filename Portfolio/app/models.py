from app.db import Base
from sqlalchemy import CheckConstraint
from sqlalchemy.orm import Mapped, MappedColumn
from sqlalchemy.ext.mutable import MutableDict
from sqlalchemy import JSON


class Portfolio(Base):

    __tablename__ = "portfolios"
    id: Mapped[int] = MappedColumn(primary_key=True)
    user: Mapped[str] = MappedColumn(unique=True, nullable=False)
    cash: Mapped[float]
    symbols: Mapped[dict] = MappedColumn(MutableDict.as_mutable(JSON), default=dict)

    __table_args__ = (
        CheckConstraint("cash >= 0", name="chk_portfolio_cash_positive"),
    )

class ReceivedOrder(Base):
    __tablename__ = "received_orders"
    idempotency_key: Mapped[str]=MappedColumn(primary_key=True)
    executed: Mapped[bool]
    reason: Mapped[str]
