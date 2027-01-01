from typing import Optional
from sqlmodel import Session, select
from models.product import Product

CATALOG_CATEGORY_MAP: dict[str, list[str]] = {
    "Table Lamp": ["Table Lamp"],
    "Plants": ["Plants"],
    "Desk Mat": ["Desk Mat"],
    "Desk Organizer": ["Desk Organizer", "Desk Organiser"],
    "Pen Holder": ["Pen Holder", "Desk Organizer", "Desk Organiser"],
    "Monitor stand": ["Monitor stand", "Montior stand"],
    "Laptop stand": ["Laptop stand"],
    "Peg Board": ["Peg Board", "Wall grid"],
    "Wall Poster": ["Wall Poster"],
"Wall Shelf": ["Wall Shelf"],
"Vase": ["Vase"],
"Clock": ["Clock"],
"Candle": ["Candle"],
}


def find_similar_products(
    session: Session,
    embedding: list[float],
    limit: int = 5,
    categories: Optional[list[str]] = None,
) -> list[dict]:
    distance_col = Product.embedding.cosine_distance(embedding).label("distance")

    stmt = select(Product, distance_col).where(Product.embedding.is_not(None))
    if categories:
        stmt = stmt.where(Product.category.in_(categories))

    stmt = stmt.order_by(distance_col).limit(limit)
    results = session.exec(stmt).all()

    return [
        {
            "product_id": str(product.id),
            "name": product.name,
            "category": product.category,
            "price": product.price,
            "image_url": product.image_url,
            "buy_link": product.buy_link,
            "style_tags": product.style_tags,
            "confidence_score": round(1.0 - float(distance), 4),
        }
        for product, distance in results
    ]


def retrieve_catalog_matches(
    session: Session,
    reference_items: list[dict],
    get_text_emb_fn,
    top_k: int = 3,
) -> list[dict]:
    enriched = []
    for item in reference_items:
        cat = item["category"]
        db_cats = CATALOG_CATEGORY_MAP.get(cat)

        matches = []
        if db_cats:
            query_text = f"{cat}: {item['description']}"
            emb = get_text_emb_fn(query_text)
            matches = find_similar_products(session, emb, limit=top_k, categories=db_cats)

        enriched.append({
            **item,
            "in_catalog": bool(matches),
            "top_product": matches[0] if matches else None,
            "alternatives": matches,
        })
    return enriched


if __name__ == "__main__":
    import sys
    from pathlib import Path
    from PIL import Image

    ROOT_DIR = Path(__file__).resolve().parents[2]
    sys.path.append(str(ROOT_DIR / "ai-pipeline" / "embeddings"))
    sys.path.append(str(ROOT_DIR / "ai-pipeline" / "detection"))

    from clip_embed import get_text_embedding
    from reference_describer import describe_reference_image
    from db.database import engine

    ref_img = Image.open(ROOT_DIR / "download (26).jpeg")
    print("1. Extracting items from reference image via Gemini...")
    ref_items = describe_reference_image(ref_img)

    print("2. Retrieving closest real products from pgvector...\n")
    with Session(engine) as session:
        rag_results = retrieve_catalog_matches(session, ref_items, get_text_embedding)

    for r in rag_results:
        print(f"• [{r['position']}] {r['category']}: {r['description']}")
        if r["top_product"]:
            p = r["top_product"]
            print(f"   ↳ MATCHED ({p['confidence_score']:.3f}): {p['name'][:55]} | ₹{p['price']}")
        else:
            print("   ↳ (Not sold in catalog — kept for room styling prompt only)")