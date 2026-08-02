import uuid
from typing import Optional
from sqlmodel import Field, SQLModel

class Job(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    status: str = Field(default="processing")
    room_image_url: Optional[str] = None
    style_reference_image_url: Optional[str] = None
    generated_image_url: Optional[str] = None
