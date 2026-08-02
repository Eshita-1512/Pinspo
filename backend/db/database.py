from sqlmodel import SQLModel, create_engine
import os

DATABASE_URL = "postgresql+asyncpg://postgres:[EMAIL_ADDRESS]:5432/pinspo"

engine = create_engine(DATABASE_URL, echo=True)

def get_session():
    from sqlmodel import Session
    with Session(engine) as session:
        yield session
