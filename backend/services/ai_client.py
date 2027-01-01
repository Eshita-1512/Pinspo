import base64
import io
import os
from pathlib import Path
from typing import Optional

import requests
from dotenv import load_dotenv
from PIL import Image

ENV_PATH = Path(__file__).resolve().parents[1] / ".env"

REQUEST_HEADERS = {
    "ngrok-skip-browser-warning": "true",
    "User-Agent": "PinspoBackend/3.1",
}

NEGATIVE_PROMPT = (
    "blurry, out of focus, distorted, low quality, deformed furniture, "
    "floating objects, ghosted objects, messy clutter, overgrown garden, "
    "row of flowerpots, extra chairs, watermark, text overlay, cartoon, 3d render"
)


def _image_to_b64(img: Image.Image, fmt: str = "JPEG") -> str:
    buf = io.BytesIO()
    img.convert("RGB").save(buf, format=fmt, quality=93)
    return base64.b64encode(buf.getvalue()).decode("utf-8")


def _b64_to_image(b64_str: str) -> Image.Image:
    return Image.open(io.BytesIO(base64.b64decode(b64_str))).convert("RGB")


def _aspect_safe_size(width: int, height: int, target_long_side: int = 960) -> tuple[int, int]:
    """Scale long side to `target_long_side`, rounded to multiples of 64 (divisible by both 32 and 64)."""
    scale = target_long_side / float(max(width, height))
    out_w = max(256, int(round(width * scale / 64)) * 64)
    out_h = max(256, int(round(height * scale / 64)) * 64)
    return out_w, out_h


def build_rag_prompt(
    rag_results: list[dict],
    scene_context: Optional[dict] = None,
    max_items: int = 6,
) -> str:
    """
    Builds a single-image room-preserving edit instruction for Qwen-Image-Edit-2511 (20B).
    By feeding ONLY the user's room photo into the diffusion transformer (and encoding the style
    reference purely through Gemini + pgvector Visual RAG), the model mathematically cannot copy
    the reference image's room layout or camera angle — it edits the user's actual room in-place.
    """
    plant_cats = {"Plants", "Vase"}
    study_items = [r for r in rag_results if r.get("category") not in plant_cats]
    green_items = [r for r in rag_results if r.get("category") in plant_cats][:1]
    selected = (study_items + green_items)[:max_items]

    desk_items: list[str] = []
    wall_items: list[str] = []

    for r in selected:
        desc = (r.get("description") or r.get("category", "study accessory")).strip().rstrip(".")
        if r.get("position") == "wall above desk":
            wall_items.append(desc)
        else:
            desk_items.append(desc)

    desk_surface = (scene_context or {}).get("desk_surface", "existing desk and drawers")
    wall_bg = (scene_context or {}).get("wall_background", "existing walls and window")
    lighting = (scene_context or {}).get("lighting_style", "warm golden study lamp lighting")

    lines = [
        f"Keep this exact room's camera angle, 3D perspective, furniture layout, {desk_surface}, {wall_bg}, chair, curtains, and wood floor completely unchanged.",
        "Remove the existing wall art and small objects currently on top of the desk.",
    ]
    if desk_items:
        lines.append(
            "Neatly arrange on top of this desk surface following its perspective with natural proportions and contact shadows: "
            + ", ".join(desk_items)
            + "."
        )
    if wall_items:
        lines.append(
            "Mount cleanly on the wall directly above this desk: " + ", ".join(wall_items) + "."
        )
    lines.append(
        f"Relight this room naturally with {lighting}. Photorealistic interior photography, sharp focus, authentic textures."
    )
    return " ".join(lines)


def generate_styled_room(
    room_image: Image.Image,
    style_image: Optional[Image.Image],
    prompt: str,
    seed: Optional[int] = None,
) -> Image.Image:
    """Calls the deployed Modal Qwen-Image-Edit-2511 /generate endpoint on `room_image`."""
    load_dotenv(ENV_PATH, override=True)
    gpu_url = (os.getenv("MODAL_API_URL") or os.getenv("COLAB_API_URL") or "").rstrip("/")
    if not gpu_url:
        raise RuntimeError("Missing MODAL_API_URL / COLAB_API_URL in backend/.env")

    out_w, out_h = _aspect_safe_size(room_image.width, room_image.height)

    # Deliberately omit `style_image_b64` so Qwen-Image-Edit edits ONLY `room_image`'s latent geometry
    # instead of reconstructing the reference photo! (`style_image` is already encoded in `prompt` via Visual RAG.)
    _ = style_image
    payload = {
        "image_b64": _image_to_b64(room_image),
        "style_image_b64": None,
        "prompt": prompt,
        "negative_prompt": NEGATIVE_PROMPT,
        "num_inference_steps": 24,
        "guidance_scale": 4.0,
        "seed": seed,
        "output_width": out_w,
        "output_height": out_h,
    }

    resp = requests.post(
        f"{gpu_url}/generate",
        json=payload,
        headers=REQUEST_HEADERS,
        timeout=300,
    )
    resp.raise_for_status()
    data = resp.json()
    return _b64_to_image(data["image_b64"])
