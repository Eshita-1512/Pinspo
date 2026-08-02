import uuid
from typing import Optional
from sqlmodel import Field, SQLModel
from sqlalchemy import Column
from pgvector.sqlalchemy import Vector

class Product(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    name: str
    category: str
    image_url: str
    price: float
    buy_link: str
    style_tags: Optional[str] = None
    
    embedding: Optional[list[float]] = Field(default=None, sa_column=Column(Vector(512)))
