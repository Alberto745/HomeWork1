from pydantic import BaseModel, Field
from datetime import date
from typing import Literal

'''
Schemas per le API dell'applicazione
'''

class OrderIn(BaseModel):
    user:str
    symbol:str
    operation:Literal["buy","sell"]
    quantity:int = Field(gt=0)

class OrderOut(OrderIn):
    id:int
    price:float
    date:date
    executed:bool
    reason:str = ""

class LastPriceOut(BaseModel):
    symbol: str
    day: date
    close: float
    stale: bool