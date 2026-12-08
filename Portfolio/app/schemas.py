from pydantic import BaseModel


class PortfolioIn(BaseModel):
    #Useful only in the registration phase
    user: str
    cash: float

class PortfolioOut(PortfolioIn):
    id: int
    symbols: dict[str, int]
