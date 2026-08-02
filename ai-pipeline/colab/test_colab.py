"""
Pinspo — Colab Server Test Script
====================================
Run this locally AFTER your Colab notebook is running.

Usage:
    python test_colab.py --url https://abc123.ngrok-free.app
    python test_colab.py --url https://abc123.ngrok-free.app --image path/to/room.jpg
    python test_colab.py --url https://abc123.ngrok-free.app --test health
    python test_colab.py --url https://abc123.ngrok-free.app --test preprocess
    python test_colab.py --url https://abc123.ngrok-free.app --test generate
    python test_colab.py --url https://abc123.ngrok-free.app --test all

Requirements (install locally, NOT in Colab):
    pip install requests Pillow
"""

import os
import argparse
import base64
import io
import json
import sys
import time
from pathlib import Path

try:
    import requests
    from PIL import Image, ImageDraw
except ImportError:
    print("❌  Missing dependencies. Run:  pip install requests Pillow")
    sys.exit(1)


# ──────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────

def encode_image(image_path: str | None) -> str:
    """
    Encode an image file to base64.
    If no path given, generates a synthetic test image (a gradient room sketch).
    """
    if image_path:
        with open(image_path, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")

    # Generate a simple synthetic room image for testing
    img = Image.new("RGB", (512, 512), color=(200, 195, 190))
    draw = ImageDraw.Draw(img)

    # Floor
    draw.polygon([(0, 400), (512, 400), (512, 512), (0, 512)], fill=(170, 150, 130))
    # Back wall
    draw.rectangle([0, 100, 512, 400], fill=(230, 225, 215))
    # Left wall line
    draw.line([(0, 100), (180, 200)], fill=(100, 90, 80), width=3)
    # Right wall line
    draw.line([(512, 100), (330, 200)], fill=(100, 90, 80), width=3)
    # Window
    draw.rectangle([200, 130, 310, 250], fill=(180, 210, 240), outline=(80, 70, 60), width=3)
    draw.line([(255, 130), (255, 250)], fill=(80, 70, 60), width=2)
    draw.line([(200, 190), (310, 190)], fill=(80, 70, 60), width=2)
    # Sofa
    draw.rectangle([80, 330, 350, 400], fill=(100, 80, 120), outline=(60, 40, 80), width=2)
    draw.rectangle([80, 310, 350, 335], fill=(120, 95, 140), outline=(60, 40, 80), width=2)

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    print("   📐 Using auto-generated synthetic room image (512×512)")
    return base64.b64encode(buf.getvalue()).decode("utf-8")


def save_result_image(b64_string: str, filename: str):
    """Decode a base64 image and save it to disk."""
    img_bytes = base64.b64decode(b64_string)
    img = Image.open(io.BytesIO(img_bytes))
    img.save(filename)
    print(f"   💾 Saved → {filename}")
    return img


def print_header(title: str):
    print()
    print("=" * 60)
    print(f"  {title}")
    print("=" * 60)


def print_result(ok: bool, label: str, detail: str = ""):
    icon = "✅" if ok else "❌"
    print(f"  {icon}  {label}", f"({detail})" if detail else "")


# ──────────────────────────────────────────────────────────────
# Test Functions
# ──────────────────────────────────────────────────────────────

def test_health(base_url: str) -> bool:
    print_header("TEST 1 · Health Check")
    try:
        t0 = time.time()
        r = requests.get(f"{base_url}/health", timeout=15)
        elapsed = (time.time() - t0) * 1000
        r.raise_for_status()
        data = r.json()
        print_result(True, "Server is alive", f"{elapsed:.0f}ms")
        print(f"   Device         : {data.get('device')}")
        print(f"   GPU            : {data.get('gpu')}")
        print(f"   Loaded pipelines: {data.get('loaded_pipelines')}")
        return True
    except requests.exceptions.ConnectionError:
        print_result(False, "Cannot reach server — is Colab running? Is the URL correct?")
    except Exception as e:
        print_result(False, f"Error: {e}")
    return False


def test_preprocess(base_url: str, image_b64: str, preprocessor: str = "canny") -> bool:
    print_header(f"TEST 2 · Preprocessor ({preprocessor})")
    payload = {"image_b64": image_b64, "preprocessor": preprocessor}
    try:
        t0 = time.time()
        r = requests.post(f"{base_url}/preprocess", params=payload, timeout=30)
        elapsed = (time.time() - t0) * 1000
        r.raise_for_status()
        data = r.json()
        out_file = f"test_edge_map_{preprocessor}.png"
        save_result_image(data["preprocessed_b64"], out_file)
        print_result(True, f"Preprocessor '{preprocessor}' worked", f"{elapsed:.0f}ms")
        return True
    except Exception as e:
        print_result(False, f"Preprocessor test failed: {e}")
        if hasattr(e, "response") and e.response is not None:
            print(f"   Server response: {e.response.text[:300]}")
    return False


def test_generate(
    base_url: str, 
    image_b64: str, 
    preprocessor: str = "depth",
    style_image_b64: str = None,
    strength: float = 0.6
) -> bool:
    print_header(f"TEST 3 · Full Generation ({preprocessor} + Img2Img)")
    
    # If using a style image, we want the AI to listen to the image, not the text!
    # So we use a generic prompt. If no style image, use the hardcoded Scandinavian one.
    if style_image_b64:
        prompt = "A beautifully decorated room, high quality, photorealistic, 4k"
    else:
        prompt = (
            "A beautiful modern Scandinavian living room, bright and airy, "
            "white walls, light oak wood flooring, cozy soft textiles, "
            "soft natural lighting, photorealistic, 4k, interior design magazine"
        )

    payload = {
        "image_b64": image_b64,
        "prompt": prompt,
        "style_image_b64": style_image_b64,
        "negative_prompt": (
            "ugly, blurry, distorted, low quality, watermark, text, "
            "new furniture, extra objects, additional items, changed layout, "
            "extra plants, extra pots, extra chairs, extra lamps, extra windows"
        ),
        "preprocessor": preprocessor,
        "strength": strength,
        "ip_adapter_scale": 0.5 if style_image_b64 else 0.0,
        "num_inference_steps": 30,
        "guidance_scale": 7.5,
        # 1.5 keeps furniture in place. Raise to 2.0 if structure still drifts.
        "controlnet_conditioning_scale": 1.5,
        "seed": 42,
        "output_width": 512,
        "output_height": 512,
    }
    print(f"   ⏳ Generating... (this takes ~30-60s on T4, please wait)")
    try:
        t0 = time.time()
        r = requests.post(f"{base_url}/generate", json=payload, timeout=300)
        elapsed = (time.time() - t0)
        r.raise_for_status()
        data = r.json()

        save_result_image(data["image_b64"], f"test_generated_{preprocessor}.png")
        save_result_image(data["preprocessed_b64"], f"test_edge_{preprocessor}.png")
        print_result(True, "Generation complete!", f"{elapsed:.1f}s")
        print(f"   Seed used: {data.get('seed_used')}")
        return True
    except requests.exceptions.Timeout:
        print_result(False, "Request timed out — generation took >5min. Check Colab logs.")
    except Exception as e:
        print_result(False, f"Generation failed: {e}")
        if hasattr(e, "response") and e.response is not None:
            print(f"   Server response: {e.response.text[:500]}")
    return False


# ──────────────────────────────────────────────────────────────
# Main
# ──────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Test the Pinspo Colab server")
    parser.add_argument(
        "--url",
        required=True,
        help="Your ngrok public URL, e.g. https://abc123.ngrok-free.app",
    )
    parser.add_argument(
        "--image",
        default=None,
        help="Path to a room image to use for testing. Defaults to a synthetic image.",
    )
    parser.add_argument(
        "--test",
        choices=["health", "preprocess", "generate", "all"],
        default="all",
        help="Which test(s) to run (default: all)",
    )
    parser.add_argument(
        "--preprocessor",
        choices=["canny", "mlsd", "depth"],
        default="depth",
        help="Which preprocessor to use for preprocess/generate tests (default: depth — best for structure)",
    )
    parser.add_argument(
        "--style-image",
        type=str,
        help="Path to an optional reference style image to inject via IP-Adapter",
    )
    parser.add_argument(
        "--strength",
        type=float,
        default=0.6,
        help="Img2Img denoising strength (0.1 - 1.0). Lower = preserves more of original image colors.",
    )
    args = parser.parse_args()

    base_url = args.url.rstrip("/")
    print(f"\n🔗 Testing Colab server at: {base_url}")

    image_b64 = encode_image(args.image)

    results = {}

    if args.test in ("health", "all"):
        results["health"] = test_health(base_url)

    if args.test in ("preprocess", "all"):
        results["preprocess"] = test_preprocess(base_url, image_b64, args.preprocessor)

    if args.test in ("generate", "all"):
        style_image_b64 = None
        if args.style_image:
            if not os.path.exists(args.style_image):
                print(f"❌ Error: Style image not found at {args.style_image}")
                sys.exit(1)
            style_image_b64 = encode_image(args.style_image)

        results["generate"] = test_generate(
            base_url, 
            image_b64, 
            preprocessor=args.preprocessor,
            style_image_b64=style_image_b64,
            strength=args.strength
        )

    # Summary
    print_header("SUMMARY")
    all_passed = True
    for name, passed in results.items():
        print_result(passed, name)
        if not passed:
            all_passed = False

    print()
    if all_passed:
        print("  🎉 All tests passed! Your Colab server is working correctly.")
        print("     Check the saved .png files in this directory to see the results.")
    else:
        print("  ⚠️  Some tests failed. Check the output above for details.")
    print()


if __name__ == "__main__":
    main()
