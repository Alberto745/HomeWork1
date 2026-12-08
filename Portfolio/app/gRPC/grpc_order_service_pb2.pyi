from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Optional as _Optional

DESCRIPTOR: _descriptor.FileDescriptor

class Order(_message.Message):
    __slots__ = ("user", "symbol", "quantity", "operation", "price")
    USER_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    QUANTITY_FIELD_NUMBER: _ClassVar[int]
    OPERATION_FIELD_NUMBER: _ClassVar[int]
    PRICE_FIELD_NUMBER: _ClassVar[int]
    user: str
    symbol: str
    quantity: int
    operation: str
    price: float
    def __init__(self, user: _Optional[str] = ..., symbol: _Optional[str] = ..., quantity: _Optional[int] = ..., operation: _Optional[str] = ..., price: _Optional[float] = ...) -> None: ...

class OrderConfirmation(_message.Message):
    __slots__ = ("user", "symbol", "quantity", "operation")
    USER_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    QUANTITY_FIELD_NUMBER: _ClassVar[int]
    OPERATION_FIELD_NUMBER: _ClassVar[int]
    user: str
    symbol: str
    quantity: int
    operation: str
    def __init__(self, user: _Optional[str] = ..., symbol: _Optional[str] = ..., quantity: _Optional[int] = ..., operation: _Optional[str] = ...) -> None: ...
