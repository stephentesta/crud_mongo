from datetime import datetime, timezone

from beanie import Document
from pydantic import BaseModel, Field


class ItemBase(BaseModel):
    name: str
    description: str | None = None
    price: float
    in_stock: bool = True


class ItemCreate(ItemBase):
    pass


class ItemUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    price: float | None = None
    in_stock: bool | None = None


class Item(Document, ItemBase):
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime | None = None

    class Settings:
        name = "items"
