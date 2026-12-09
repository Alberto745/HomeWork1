from pydantic import BaseModel, Field
from datetime import date

'''
Schemas per le API dell'applicazione
'''

class OrderIn(BaseModel):
    user:str
    symbol:str
    operation:str
    quantity:int = Field(gt=0)

class OrderOut(OrderIn):
    id:int

class LastPriceOut(BaseModel):
    symbol: str
    day: date
    close: float
    stale: bool