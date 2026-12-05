from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

# BASE

class UserBase(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    email: EmailStr = Field(max_length=120)

class ReceiptBase(BaseModel):
    retailer: str = Field(min_length=1, max_length=100)
    purchase_date: date | None = None
    currency: str = Field(min_length=1, max_length=10)
    total: Decimal = Field(ge=0)

class ItemBase(BaseModel):
    description: str = Field(min_length=1, max_length=200)
    amount: Decimal | None = None
    exp_date: date | None = None
    storage_loc: str | None = Field(default=None, min_length=1, max_length=50)

# CREATE

class UserCreate(UserBase):
    pass

class ItemCreate(ItemBase):
    raw_description: str | None = None
    quantity: int = Field(default=1, ge=1)

class ReceiptCreate(ReceiptBase):
    user_id: int | None = None
    raw_retailer: str | None = None
    items: list[ItemCreate]

# Response

class UserResponse(UserBase):
    model_config = ConfigDict(from_attributes=True)

    id:int
    image_file: str | None
    image_path: str 

class ItemResponse(ItemBase):
    model_config = ConfigDict(from_attributes=True)
    id: int

class ReceiptResponse(ReceiptBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    raw_retailer : str | None = None
    items: list[ItemResponse]