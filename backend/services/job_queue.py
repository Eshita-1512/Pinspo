"""
Pinspo — Async Generation & Visual RAG Worker
=============================================
Orchestrates the full end-to-end pipeline in the background for a Job:
  1. Gemini 2.5 Flash extracts structured items + positions from the style reference image
  2. CLIP + pgvector retrieves matching products from the 384-item catalog
  3. Builds a compact (<75-token) spatial RAG prompt and calls the GPU /generate server
  4. OwlViT detects generated objects -> crops each -> matches via CLIP + pgvector -> stores Hotspots
"""

import logging
import math
import sys
import uuid
from pathlib import Path

from PIL import Image
from sqlmodel import Session

ROOT_DIR = Path(__file__).resolve().parents[2]
for sub in ("embeddings", "detection"):
    p = str(ROOT_DIR / "ai-pipeline" / sub)
    if p not in sys.path:
        sys.path.append(p)

from clip_embed import get_embedding, get_hybrid_embedding, get_text_embedding
from grounding_dino import detect_hotspots
from reference_describer import analyze_room_and_style

from db.database import engine
from models.hotspot import Hotspot
from models.job import Job
from services.ai_client import build_rag_prompt, generate_styled_room
from services.product_matching import (
    CATALOG_CATEGORY_MAP,
    find_similar_products,
    retrieve_catalog_matches,
)

logger = logging.getLogger("pinspo-worker")

UPLOAD_DIR = Path(__file__).resolve().parents[1] / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

# Maps open-vocabulary OwlViT labels -> canonical Pinspo catalog categories
DETECTION_LABEL_MAP: dict[str, str] = {
    "table lamp": "Table Lamp",
    "potted plant": "Plants",
    "flower vase": "Vase",
    "desk mat": "Desk Mat",
    "desk organizer": "Desk Organizer",
    "pen holder": "Pen Holder",
    "monitor stand": "Monitor stand",
    "laptop stand": "Laptop stand",
    "pegboard": "Peg Board",
    "poster": "Wall Poster",
    "wall shelf": "Wall Shelf",
    "desk clock": "Clock",
    "jar candle": "Candle",
}


def _box_iou(b1: tuple[int, int, int, int], b2: tuple[int, int, int, int]) -> float:
    """Standard Intersection-over-Union (does NOT penalize small items sitting on a shelf or desk mat)."""
    ix0, iy0 = max(b1[0], b2[0]), max(b1[1], b2[1])
    ix1, iy1 = min(b1[2], b2[2]), min(b1[3], b2[3])
    inter = max(0, ix1 - ix0) * max(0, iy1 - iy0)
    if inter == 0:
        return 0.0
    a1 = max(1, (b1[2] - b1[0]) * (b1[3] - b1[1]))
    a2 = max(1, (b2[2] - b2[0]) * (b2[3] - b2[1]))
    return inter / float(a1 + a2 - inter)


def _deduplicate_detections(
    detections: list[dict],
    min_distance_pct: float = 4.2,
    max_hotspots: int = 16,
) -> list[dict]:
    """
    Keeps all distinct shoppable objects in the room (including items sitting on shelves or desk mats,
    and multiple lamps/plants/candles/posters), merging only true duplicate boxes on the exact same object.
    """
    kept: list[dict] = []
    for det in detections:
        cat_key = det.get("category") or det.get("label", "")
        duplicate = any(
            math.hypot(det["x_percent"] - k["x_percent"], det["y_percent"] - k["y_percent"]) < min_distance_pct
            or (
                (k.get("category") or k.get("label", "")) == cat_key
                and _box_iou(det["box"], k["box"]) > 0.65
            )
            for k in kept
        )
        if not duplicate:
            kept.append(det)
        if len(kept) >= max_hotspots:
            break
    return kept


def process_generation_job(job_id: uuid.UUID, room_path: Path, style_path: Path) -> None:
    """Background task executed after POST /generate returns job_id."""
    logger.info(f"🚀 Starting generation job {job_id}")
    try:
        room_img = Image.open(room_path).convert("RGB")
        style_img = Image.open(style_path).convert("RGB")

        # 1. Room + Reference Multimodal Analysis & pgvector Catalog Retrieval (RAG)
        logger.info(f"[{job_id}] Step 1/4: Analyzing room architecture & style reference via Gemini...")
        scene = analyze_room_and_style(room_img, style_img)
        ref_items = scene["items"]

        with Session(engine) as session:
            rag_results = retrieve_catalog_matches(session, ref_items, get_text_embedding)

        prompt = build_rag_prompt(rag_results, scene_context=scene)
        logger.info(f"[{job_id}] Step 2/4: RAG prompt -> {prompt}")

        # 2. Controlled Room Generation on GPU Server
        logger.info(f"[{job_id}] Step 3/4: Generating styled room image...")
        generated_img = generate_styled_room(room_img, style_img, prompt=prompt)

        gen_filename = f"{job_id}_generated.png"
        generated_img.save(UPLOAD_DIR / gen_filename, format="PNG")
        generated_url = f"/uploads/{gen_filename}"

        # 3. Detect Hotspots on Generated Image & Match Each Crop via Hybrid CLIP + pgvector
        logger.info(f"[{job_id}] Step 4/4: Detecting hotspots & matching products...")
        raw_detections = detect_hotspots(
            generated_img,
            candidate_labels=list(DETECTION_LABEL_MAP.keys()),
            threshold=0.10,
        )
        detections = _deduplicate_detections(raw_detections)

        with Session(engine) as session:
            job = session.get(Job, job_id)
            if not job:
                return

            for det in detections:
                canonical_cat = det.get("category") or DETECTION_LABEL_MAP.get(det["label"])
                db_cats = CATALOG_CATEGORY_MAP.get(canonical_cat) if canonical_cat else None

                desc_hint = f"{canonical_cat}: {det.get('description', canonical_cat)}"
                crop_emb = get_hybrid_embedding(det["crop"], desc_hint, image_weight=0.60)
                matches = find_similar_products(session, crop_emb, limit=1, categories=db_cats)
                if not matches:
                    continue

                best = matches[0]
                session.add(
                    Hotspot(
                        job_id=job_id,
                        product_id=uuid.UUID(best["product_id"]),
                        x_percent=det["x_percent"],
                        y_percent=det["y_percent"],
                        confidence_score=best["confidence_score"],
                    )
                )

            job.generated_image_url = generated_url
            job.status = "done"
            session.add(job)
            session.commit()

        logger.info(f"✅ Job {job_id} complete with {len(detections)} hotspots!")

    except Exception as e:
        logger.error(f"❌ Job {job_id} failed: {e}", exc_info=True)
        with Session(engine) as session:
            job = session.get(Job, job_id)
            if job:
                job.status = "failed"
                session.add(job)
                session.commit()
