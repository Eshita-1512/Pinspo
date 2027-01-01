import uuid
from typing import Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlmodel import Session, select

from db.database import get_session
from models.product import Product
from services.product_matching import CATALOG_CATEGORY_MAP

router = APIRouter(prefix="/products", tags=["Products"])

# Reverse lookup to normalize messy CSV category spellings (e.g. "Montior stand" -> "Monitor stand")
_CANONICAL_CATEGORY = {
    variant: canonical
    for canonical, variants in CATALOG_CATEGORY_MAP.items()
    for variant in variants
}


class ProductRead(BaseModel):
    id: uuid.UUID
    name: str
    category: str
    image_url: str
    price: float
    buy_link: str
    style_tags: Optional[str] = None


@router.get("/categories", response_model=list[str])
def list_categories():
    """Returns clean canonical category names for the Catalogue pill filter."""
    return list(CATALOG_CATEGORY_MAP.keys())


@router.get("", response_model=list[ProductRead])
def list_products(
    category: Optional[str] = Query(default=None, description="Filter by category name"),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    session: Session = Depends(get_session),
):
    """Returns products from the catalog (excluding 512-dim embeddings), optionally filtered by category."""
    stmt = select(Product)

    if category:
        db_cats = CATALOG_CATEGORY_MAP.get(category, [category])
        stmt = stmt.where(Product.category.in_(db_cats))

    stmt = stmt.offset(offset).limit(limit)
    rows = session.exec(stmt).all()

    return [
        ProductRead(
            id=p.id,
            name=p.name,
            category=_CANONICAL_CATEGORY.get(p.category, p.category),
            image_url=p.image_url,
            price=p.price,
            buy_link=p.buy_link,
            style_tags=p.style_tags,
        )
        for p in rows
    ]
