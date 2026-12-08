from pydantic import BaseModel, Field


class PortfolioIn(BaseModel):
    #Useful only in the registration fase
    user: str
    cash: float

class PortfolioOut(PortfolioIn):
    id: int
    symbols: dict[str, int]
