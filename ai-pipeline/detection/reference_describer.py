import json
import os
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from google import genai
from google.genai import types
from PIL import Image
from pydantic import BaseModel

ROOT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(ROOT_DIR / "backend" / ".env")

GEMINI_MODELS = (
    "gemini-3.5-flash-lite",
    "gemini-2.5-flash",
    "gemini-3.7-flash",
    "gemini-3.8-flash",
)


class ReferenceItem(BaseModel):
    category: str      # e.g. "Table Lamp", "Books & Notebooks", "Desk Organizer", "Wall Shelf", "Wall Poster"
    description: str   # concise 4-7 word visual phrase (e.g. "white articulated architect desk lamp")
    position: Literal["left of desk", "center of desk", "right of desk", "wall above desk"]


class SceneAnalysis(BaseModel):
    desk_surface: str     # concise 4-7 word description of Image 1's actual desk colour & structure
    wall_background: str  # concise 3-6 word description of Image 1's actual wall colour & background
    lighting_style: str   # concise 4-7 word description of Image 2's lighting mood
    items: list[ReferenceItem]


def _prep_vlm_image(img: Image.Image, max_side: int = 768) -> Image.Image:
    im = img.convert("RGB").copy()
    im.thumbnail((max_side, max_side), Image.LANCZOS)
    return im


def _call_gemini_json(contents: list, schema) -> dict | list:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY in backend/.env")

    client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=20000))
    last_err = None
    for model_name in GEMINI_MODELS:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=contents,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=schema,
                    temperature=0.1,
                ),
            )
            return json.loads(response.text)
        except Exception as e:
            last_err = e
            print(f"Warning: {model_name} unavailable ({e}), trying fallback...")

    raise RuntimeError(f"All Gemini models failed: {last_err}")


def analyze_room_and_style(room_image: Image.Image, style_image: Image.Image) -> dict:
    """
    Single multimodal Gemini call inspecting BOTH:
      - Image 1 (user's room): preserves the user's true desk material/colour and wall background
      - Image 2 (style reference): extracts lighting mood + up to 7 functional study & wall decor items
    """
    prompt = (
        "You are given TWO images:\n"
        "- IMAGE 1 is the user's current desk/room photo.\n"
        "- IMAGE 2 is the target Pinterest style reference photo.\n\n"
        "Return a JSON object with:\n"
        "1. desk_surface: concise 4-7 word phrase describing IMAGE 1's actual desk material, colour, and drawers "
        "(e.g. 'matte white desk with white drawers' or 'light oak wood desk with white drawers'). Ignore removable clutter on top.\n"
        "2. wall_background: concise 3-6 word phrase describing IMAGE 1's bare wall colour/corner/curtain "
        "(ignore any removable board/poster hanging on the wall).\n"
        "3. lighting_style: concise 4-7 word phrase describing IMAGE 2's lighting mood "
        "(e.g. 'warm golden lamp and amber LED glow' or 'bright clean natural daylight').\n"
        "4. items: distinct, prominent study gear and wall decor items seen in IMAGE 2 (maximum 7 unique items; "
        "prioritize functional study items like open notebooks/planners/books, desk organizer, pen holder, table lamp, "
        "laptop/tablet, desk mat, wall shelf, pegboard, wall posters; include AT MOST 1 small plant/flower item; "
        "exclude the desk itself, chair, and floor). For each item:\n"
        "   - category: closest match from [Table Lamp, Desk Organizer, Pen Holder, Books & Notebooks, Desk Mat, "
        "Monitor stand, Laptop stand, Peg Board, Wall Poster, Wall Shelf, Clock, Candle, Plants, Vase, Laptop]\n"
        "   - description: crisp 4-6 word phrase with colour, shape, and item type\n"
        "   - position: one of ['left of desk', 'center of desk', 'right of desk', 'wall above desk']"
    )
    return _call_gemini_json([_prep_vlm_image(room_image), _prep_vlm_image(style_image), prompt], SceneAnalysis)


def describe_reference_image(image: Image.Image) -> list[dict]:
    """Standalone helper when only a style reference image is provided."""
    prompt = (
        "Inspect this study-desk style reference photo carefully. "
        "List up to 7 distinct study gear and wall decor items "
        "(prioritize books/notebooks/planners, organizers, table lamp, desk mat, laptop/tablet, wall shelf, pegboard, posters; "
        "include AT MOST 1 plant/flower item; exclude the desk itself, chair, floor, or window). "
        "For each item:\n"
        "- category: closest match from [Table Lamp, Desk Organizer, Pen Holder, Books & Notebooks, Desk Mat, "
        "Monitor stand, Laptop stand, Peg Board, Wall Poster, Wall Shelf, Clock, Candle, Plants, Vase, Laptop]\n"
        "- description: crisp 4-6 word visual phrase with exact colour, shape, and material\n"
        "- position: where it sits relative to the desk"
    )
    return _call_gemini_json([_prep_vlm_image(image), prompt], list[ReferenceItem])


if __name__ == "__main__":
    room_img = Image.open(ROOT_DIR / "download (25).jpeg")
    ref_img = Image.open(ROOT_DIR / "download (26).jpeg")
    scene = analyze_room_and_style(room_img, ref_img)
    print("Desk:", scene["desk_surface"])
    print("Wall:", scene["wall_background"])
    print("Light:", scene["lighting_style"])
    print(f"Extracted {len(scene['items'])} unique items:\n")
    for i, item in enumerate(scene["items"], 1):
        print(f"  {i}. [{item['position']}] {item['category']}: {item['description']}")
