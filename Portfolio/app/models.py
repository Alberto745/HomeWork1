from db import Base
from sqlalchemy import CheckConstraint
from sqlalchemy.orm import Mapped, MappedColumn


class Portfolio(Base):

    __tablename__ = "portfolios"
    id: Mapped[int] = MappedColumn(primary_key=True)
    cash: Mapped[float]
    symbols: Mapped[dict]

    __table_args__ = (
        CheckConstraint("cash > 0", name = "chk_portfolio_cash_positive")
    )