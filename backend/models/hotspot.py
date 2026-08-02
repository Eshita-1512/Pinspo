import uuid
from sqlmodel import Field, SQLModel

class Hotspot(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    job_id: uuid.UUID = Field(foreign_key="job.id")
    product_id: uuid.UUID = Field(foreign_key="product.id")
    x_percent: float
    y_percent: float
    confidence_score: float
