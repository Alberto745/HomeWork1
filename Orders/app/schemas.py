from pydantic import BaseModel, Field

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
    pass