"""
Pinspo — Local GPU Server Test Client
=====================================
Tests the live Kaggle / Colab GPU server configured in backend/.env (COLAB_API_URL).

Examples:
    python ai-pipeline/colab/test_colab.py --test health
    python ai-pipeline/colab/test_colab.py --image "download (25).jpeg" --style-image "download (26).jpeg" --test generate
"""

import argparse
import base64
import io
import os
import sys
import time
from pathlib import Path

import requests
from PIL import Image

NGROK_HEADERS = {
    "ngrok-skip-browser-warning": "true",
    "User-Agent": "PinspoTestClient/2.0",
}


def load_default_url() -> str | None:
    env_path = Path(__file__).resolve().parents[2] / "backend" / ".env"
    if env_path.exists():
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.startswith("COLAB_API_URL="):
                    url = line.strip().split("=", 1)[1].strip()
                    if url and "YOUR-NGROK-URL" not in url.upper():
                        return url
    return None


def encode_image(image_path: str, max_side: int = 1024) -> tuple[str, int, int]:
    """Encode an image to base64 and compute aspect-ratio-preserving dimensions (multiples of 64)."""
    with Image.open(image_path) as im:
        w, h = im.size
    scale = max_side / float(max(w, h))
    out_w = max(256, int(round(w * scale / 64)) * 64)
    out_h = max(256, int(round(h * scale / 64)) * 64)
    with open(image_path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8"), out_w, out_h


def save_b64_image(b64_string: str, filename: str):
    img = Image.open(io.BytesIO(base64.b64decode(b64_string)))
    img.save(filename)
    print(f"   💾 Saved → {filename}")


def test_health(base_url: str) -> bool:
    print("\n=== TEST · Health Check ===")
    try:
        t0 = time.time()
        r = requests.get(f"{base_url}/health", headers=NGROK_HEADERS, timeout=15)
        r.raise_for_status()
        data = r.json()
        print(f"  ✅ Alive ({(time.time() - t0) * 1000:.0f}ms) | GPU: {data.get('gpu')} | Loaded: {data.get('loaded_pipelines')}")
        return True
    except Exception as e:
        print(f"  ❌ Health check failed: {e}")
        return False


def test_generate(
    base_url: str,
    room_path: str,
    style_path: str | None = None,
    custom_prompt: str | None = None,
    strength: float = 0.76,
    ip_scale: float = 0.28,
    preprocessor: str = "canny",
) -> bool:
    print(f"\n=== TEST · Room Generation ({preprocessor}) ===")
    room_b64, out_w, out_h = encode_image(room_path, max_side=896)
    style_b64 = encode_image(style_path, max_side=896)[0] if style_path else None

    prompt = custom_prompt or (
        "aesthetic organized study workspace on clean study desk, warm study lamp lighting, "
        "on desk white table lamp, open spiral notebook, clear stationery organizer, laptop on desk mat, "
        "on wall motivational quote poster, solid objects with contact shadows, sharp focus, photorealistic interior"
    )

    payload = {
        "image_b64": room_b64,
        "style_image_b64": style_b64,
        "prompt": prompt,
        "negative_prompt": (
            "ugly, blurry, out of focus, motion blur, distorted, low quality, bad anatomy, deformed, "
            "floating objects, transparent, ghosted, double exposure, faded objects, "
            "multiple plants, garden, greenhouse, row of flowerpots, overgrown foliage, "
            "grainy, watermark, signature, cartoon, 3d render, messy clutter"
        ),
        "preprocessor": preprocessor,
        "strength": strength,
        "ip_adapter_scale": ip_scale if style_b64 else 0.0,
        "num_inference_steps": 45,
        "guidance_scale": 7.5,
        "controlnet_conditioning_scale": 0.88,
        "control_guidance_start": 0.0,
        "control_guidance_end": 0.80,
        "clean_tabletop": True,
        "preserve_floor_and_chair": True,
        "seed": 42,
        "output_width": out_w,
        "output_height": out_h,
    }

    try:
        t0 = time.time()
        r = requests.post(f"{base_url}/generate", json=payload, headers=NGROK_HEADERS, timeout=300)
        r.raise_for_status()
        data = r.json()
        save_b64_image(data["image_b64"], f"test_generated_{preprocessor}.png")
        save_b64_image(data["preprocessed_b64"], f"test_edge_{preprocessor}.png")
        print(f"  ✅ Completed in {time.time() - t0:.1f}s (size: {out_w}×{out_h}, seed: {data.get('seed_used')})")
        return True
    except Exception as e:
        print(f"  ❌ Generation failed: {e}")
        if hasattr(e, "response") and e.response is not None:
            print(f"     Server response: {e.response.text[:400]}")
        return False


def main():
    parser = argparse.ArgumentParser(description="Test the Pinspo GPU server")
    parser.add_argument("--url", default=load_default_url(), help="Server URL (defaults to COLAB_API_URL in backend/.env)")
    parser.add_argument("--test", choices=["health", "generate"], default="health")
    parser.add_argument("--image", default="download (25).jpeg", help="Room photo path")
    parser.add_argument("--style-image", default=None, help="Style reference photo path")
    parser.add_argument("--prompt", default=None, help="Custom diffusion prompt")
    parser.add_argument("--strength", type=float, default=0.76)
    parser.add_argument("--ip-scale", type=float, default=0.28)
    parser.add_argument("--preprocessor", choices=["canny", "depth"], default="canny")
    args = parser.parse_args()

    if not args.url:
        print("❌ Error: Set COLAB_API_URL in backend/.env or pass --url")
        sys.exit(1)

    base_url = args.url.rstrip("/")
    print(f"🔗 Target server: {base_url}")

    if args.test == "health":
        ok = test_health(base_url)
    else:
        if not os.path.exists(args.image):
            print(f"❌ Room image not found: {args.image}")
            sys.exit(1)
        ok = test_generate(
            base_url,
            room_path=args.image,
            style_path=args.style_image,
            custom_prompt=args.prompt,
            strength=args.strength,
            ip_scale=args.ip_scale,
            preprocessor=args.preprocessor,
        )

    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
