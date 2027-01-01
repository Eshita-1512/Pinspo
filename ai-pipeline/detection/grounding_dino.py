"""
Pinspo — Precision Shoppable Hotspot Detector
=============================================
Primary: Gemini Flash native 2D spatial grounding (`box_2d` + surface `point_2d`)
         for exact object labels and on-surface hotspot coordinates.
Fallback: `google/owlvit-base-patch32` zero-shot object detection when offline.
"""

import json
import os
from pathlib import Path
from typing import List, Optional

from dotenv import load_dotenv
from PIL import Image
from pydantic import BaseModel

ROOT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(ROOT_DIR / "backend" / ".env")

ALLOWED_CATEGORIES = [
    "Table Lamp",
    "Desk Organizer",
    "Pen Holder",
    "Desk Mat",
    "Monitor stand",
    "Laptop stand",
    "Peg Board",
    "Wall Poster",
    "Wall Shelf",
    "Clock",
    "Candle",
    "Plants",
    "Vase",
]

GEMINI_MODELS = (
    "gemini-3.5-flash-lite",
    "gemini-2.5-flash",
    "gemini-3.7-flash",
)

_owl_detector = None


class _GeminiDetection(BaseModel):
    category: str
    visual_description: str
    box_2d: list[int]    # [ymin, xmin, ymax, xmax] normalized 0..1000
    point_2d: list[int]  # [y, x] normalized 0..1000 directly on the solid surface of the item


def _detect_with_gemini(img_rgb: Image.Image) -> List[dict]:
    from google import genai
    from google.genai import types

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY")

    client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=20000))
    vlm_img = img_rgb.copy()
    vlm_img.thumbnail((768, 768), Image.LANCZOS)

    allowed_str = ", ".join(ALLOWED_CATEGORIES)
    prompt = (
        "Exhaustively detect EVERY distinct shoppable decor item, lighting fixture, wall art piece, and study accessory visible anywhere in this room photo.\n"
        f"Map each item to its closest category from this exact list: [{allowed_str}].\n"
        "Scan all three zones carefully so you do not miss smaller items:\n"
        "1. Wall & floating shelves: detect the Wall Shelf itself (place its point_2d on the shelf board), PLUS every individual Clock, Candle, Plants, Vase, or Wall Poster/frame sitting on or hanging near the shelf.\n"
        "2. Desk surface & lighting: detect every Table Lamp (if there are two lamps, detect BOTH), Desk Mat, Laptop stand (including angled tablet/laptop stands), Monitor stand, Desk Organizer, Pen Holder, Candle, Clock, Plants, and Vase.\n"
        "3. Wall art & grids: detect each distinct framed print or standout Wall Poster (up to 4 individual posters if there is a large collage) and any Peg Board.\n"
        "Exclude only bare walls, floor, chair, the main desk furniture body, open paper notebooks, and laptop/tablet screens themselves.\n"
        "Return up to 15 items. For each item provide:\n"
        "- category: exact string from the allowed category list\n"
        "- visual_description: concise 4-7 word phrase describing exact colour, material, and shape\n"
        "- box_2d: tight 2D bounding box [ymin, xmin, ymax, xmax] on a 0..1000 scale\n"
        "- point_2d: [y, x] on a 0..1000 scale placed directly ON the visible solid surface of that specific item so dots never overlap"
    )

    last_err = None
    raw_items = None
    for model_name in GEMINI_MODELS:
        try:
            resp = client.models.generate_content(
                model=model_name,
                contents=[vlm_img, prompt],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=list[_GeminiDetection],
                    temperature=0.0,
                ),
            )
            raw_items = json.loads(resp.text)
            break
        except Exception as e:
            last_err = e

    if raw_items is None:
        raise RuntimeError(f"Gemini spatial detection failed: {last_err}")

    w, h = img_rgb.size
    allowed_lookup = {c.lower(): c for c in ALLOWED_CATEGORIES}
    detections: List[dict] = []

    for item in raw_items:
        cat = allowed_lookup.get(str(item.get("category", "")).strip().lower())
        box = item.get("box_2d") or []
        if not cat or len(box) != 4:
            continue

        ymin, xmin, ymax, xmax = [max(0, min(1000, int(v))) for v in box]
        if xmax - xmin < 12 or ymax - ymin < 12:
            continue

        x0, y0 = int(xmin / 1000.0 * w), int(ymin / 1000.0 * h)
        x1, y1 = int(xmax / 1000.0 * w), int(ymax / 1000.0 * h)
        if x1 - x0 < 8 or y1 - y0 < 8:
            continue

        pt = item.get("point_2d") or []
        if len(pt) == 2 and ymin <= pt[0] <= ymax and xmin <= pt[1] <= xmax:
            py_norm, px_norm = int(pt[0]), int(pt[1])
        else:
            py_norm, px_norm = (ymin + ymax) // 2, (xmin + xmax) // 2

        detections.append(
            {
                "label": cat,
                "category": cat,
                "description": str(item.get("visual_description") or cat).strip(),
                "score": 0.95,
                "box": (x0, y0, x1, y1),
                "x_percent": round(px_norm / 10.0, 1),
                "y_percent": round(py_norm / 10.0, 1),
                "crop": img_rgb.crop((x0, y0, x1, y1)),
            }
        )

    return detections


def _detect_with_owlvit(
    img_rgb: Image.Image,
    candidate_labels: List[str],
    threshold: float,
) -> List[dict]:
    global _owl_detector
    import torch
    from transformers import pipeline

    if _owl_detector is None:
        device = 0 if torch.cuda.is_available() else -1
        _owl_detector = pipeline(
            model="google/owlvit-base-patch32",
            task="zero-shot-object-detection",
            device=device,
        )

    w, h = img_rgb.size
    raw_results = _owl_detector(img_rgb, candidate_labels=candidate_labels)
    detections: List[dict] = []
    for r in raw_results:
        if r["score"] < threshold:
            continue
        b = r["box"]
        x0, y0 = max(0, int(b["xmin"])), max(0, int(b["ymin"]))
        x1, y1 = min(w, int(b["xmax"])), min(h, int(b["ymax"]))
        if x1 - x0 < 12 or y1 - y0 < 12:
            continue
        detections.append(
            {
                "label": r["label"],
                "description": r["label"],
                "score": round(float(r["score"]), 4),
                "box": (x0, y0, x1, y1),
                "x_percent": round(100.0 * (x0 + x1) / (2.0 * w), 1),
                "y_percent": round(100.0 * (y0 + y1) / (2.0 * h), 1),
                "crop": img_rgb.crop((x0, y0, x1, y1)),
            }
        )
    detections.sort(key=lambda d: d["score"], reverse=True)
    return detections


def detect_hotspots(
    image: Image.Image,
    candidate_labels: Optional[List[str]] = None,
    threshold: float = 0.12,
) -> List[dict]:
    """
    Detects shoppable items in `image` with exact on-object `(x_percent, y_percent)`
    coordinates, canonical category labels, and cropped PIL patches for CLIP matching.
    """
    img_rgb = image.convert("RGB")
    try:
        return _detect_with_gemini(img_rgb)
    except Exception as e:
        print(f"Warning: Gemini hotspot detection unavailable ({e}), falling back to OwlViT...")
        labels = candidate_labels or [c.lower() for c in ALLOWED_CATEGORIES]
        return _detect_with_owlvit(img_rgb, labels, threshold)
