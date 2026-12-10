from pydantic import BaseModel


class PortfolioIn(BaseModel):
    #Useful only in the registration phase
    user: str

class PortfolioOut(PortfolioIn):
    id: int
    cash:float
    symbols: dict[str, int]
