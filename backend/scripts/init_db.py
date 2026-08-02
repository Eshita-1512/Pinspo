from sqlmodel import SQLModel, Session
from sqlalchemy import text
from db.database import engine
from models.product import Product
from models.job import Job
from models.hotspot import Hotspot

def init_db():
    print("Enabling pgvector extension...")
    with Session(engine) as session:
        session.execute(text("CREATE EXTENSION IF NOT EXISTS vector;"))
        session.commit()
        
    print("Creating tables in the database...")
    SQLModel.metadata.create_all(engine)
    print("Tables created successfully!")

if __name__ == "__main__":
    init_db()
