import sys
from io import BytesIO
from pathlib import Path

import pandas as pd
import requests
from huggingface_hub import hf_hub_download
from PIL import Image
from sqlmodel import Session, select

ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT_DIR / "ai-pipeline" / "embeddings"))

from clip_embed import get_hybrid_embedding
from db.database import engine
from models.product import Product

# Maps IKEA category_3 -> clean Pinspo catalog categories
IKEA_CATEGORY_MAP = {
    "Wall Art and Wall Painting": "Wall Poster",
    "Picture & Photo Frames": "Wall Poster",
    "Collage photo frames": "Wall Poster",
    "Picture ledges": "Wall Shelf",
    "Vases": "Vase",
    "Alarm clocks": "Clock",
    "Wall & table clocks": "Clock",
    "Scented candles": "Candle",
    "Candle holders": "Candle",
}


def clean_price(val) -> float:
    if pd.isna(val):
        return 0.0
    try:
        return float(str(val).replace(",", "").strip())
    except ValueError:
        return 0.0


def load_ikea_rows() -> list[dict]:
    csv_file = hf_hub_download(
        repo_id="crawlfeeds/IKEA-Home-Decor-Furniture-Dataset",
        filename="crawlfeeds_ikea__limit-100000_category_1-home-decor_20260409_190938.csv",
        repo_type="dataset",
    )
    df = pd.read_csv(csv_file)
    items = []
    for _, row in df.iterrows():
        cat3 = str(row.get("category_3", "")).strip()
        mapped_cat = IKEA_CATEGORY_MAP.get(cat3)
        if not mapped_cat:
            continue

        desc = "" if pd.isna(row.get("description")) else str(row["description"]).strip()
        # Skip tiny mounting hardware like adhesive hooks or double-sided tape
        if ("hook" in desc.lower() and "organiser" not in desc.lower()) or "tape" in desc.lower():
            continue

        brand_name = str(row["product_name"]).strip()
        full_name = f"IKEA {brand_name} — {desc}" if desc else f"IKEA {brand_name}"
        img_url = str(row.get("primary_image", "")).strip()
        buy_url = str(row.get("product_url", "")).strip()
        if not img_url.startswith("http"):
            continue

        items.append({
            "name": full_name,
            "category": mapped_cat,
            "image_url": img_url,
            "price": clean_price(row.get("price")),
            "buy_link": buy_url,
            "style_tags": "Minimalist, Scandinavian, IKEA",
        })
    return items


def load_local_csv_rows() -> list[dict]:
    df = pd.read_csv(ROOT_DIR / "Product_catalogue - Sheet1.csv")
    items = []
    for _, row in df.iterrows():
        items.append({
            "name": str(row["Product name"]).strip(),
            "category": str(row["Category"]).strip(),
            "image_url": str(row["Image URL"]).strip(),
            "price": clean_price(row["Price"]),
            "buy_link": str(row["Affiliate link"]).strip(),
            "style_tags": None if pd.isna(row["Style tags"]) else str(row["Style tags"]).strip(),
        })
    return items


def seed_catalog():
    all_items = load_local_csv_rows() + load_ikea_rows()
    print(f"Total candidate products (Amazon + IKEA India): {len(all_items)}")

    inserted, skipped, failed = 0, 0, 0

    with Session(engine) as session:
        existing_urls = set(session.exec(select(Product.image_url)).all())
        print(f"Already in Postgres: {len(existing_urls)} products (will skip duplicates).\n")

        for idx, item in enumerate(all_items, 1):
            if item["image_url"] in existing_urls:
                skipped += 1
                continue

            try:
                resp = requests.get(item["image_url"], timeout=10)
                resp.raise_for_status()
                img = Image.open(BytesIO(resp.content)).convert("RGB")

                text_desc = f"{item['category']}: {item['name']}"
                emb = get_hybrid_embedding(img, text_desc)

                session.add(Product(**item, embedding=emb))
                existing_urls.add(item["image_url"])
                inserted += 1

                if inserted % 25 == 0:
                    session.commit()  # commit in batches of 25 so progress is saved
                print(f"[{idx}/{len(all_items)}] Embedded ({item['category']}): {item['name'][:50]}")
            except Exception as e:
                failed += 1
                print(f"[{idx}/{len(all_items)}] FAILED ({item['name'][:30]}): {e}")

        session.commit()

    print(f"\nDone! Inserted: {inserted} | Skipped existing: {skipped} | Failed: {failed}")


if __name__ == "__main__":
    seed_catalog()
