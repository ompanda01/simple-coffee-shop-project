"""Shapes of the data going in and out of the API. FastAPI rejects bad input with a 422."""
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

# Same values as the ENUMs in init.sql: bad data is stopped by the API and by the database.
Category = Literal['coffee' , 'cold_brew' , 'chai' , 'bakery' , 'sandwich' , 'french fries' ,
    'spicy wings' , 'crispy mushroom' , 'seafood mix' ,
    'milk tea' , 'leamon tea' , 'jasmine tea' , 'tea' , 'snacks']
Size = Literal["small", "medium", "large", "extra_large"]


class MenuItemIn(BaseModel):
    """What a client sends to create or update an item."""

    name: str = Field(min_length=1, max_length=100)
    category: Category
    # Decimal, never float, for money: in Python 0.1 + 0.2 == 0.30000000000000004.
    # max_digits=5 matches DECIMAL(5, 2) in init.sql: up to 999.99.
    price: Decimal = Field(gt=0, max_digits=5, decimal_places=2)
    size: Size
    is_vegan: bool = True  # same default as init.sql
    caffeine_mg: int = Field(default=0, ge=0)


class MenuItem(MenuItemIn):
    """What the API sends back."""

    id: int
    created: datetime


class AskIn(BaseModel):
    """Customer ka sawaal."""
    question: str = Field(min_length=1 , max_length=300)



