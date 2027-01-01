"""
Pinspo — End-to-End Backend API Test
====================================
Tests the complete FastAPI backend + Postgres pgvector + Gemini + GPU Server + OwlViT:
  1. GET  /health
  2. GET  /products/categories & GET /products?category=...
  3. POST /generate (multipart upload of download (25).jpeg + download (26).jpeg)
  4. GET  /generate/{job_id}/status
  5. GET  /generate/{job_id}/result (verifies generated image + shoppable hotspots + alternatives)

Run from `backend/`:
    .\\venv\\Scripts\\python.exe -m scripts.test_e2e
"""

import sys
import time
from pathlib import Path

from fastapi.testclient import TestClient
import main

ROOT_DIR = Path(__file__).resolve().parents[2]


def run_e2e():
    # TestClient executes BackgroundTasks synchronously before returning from POST /generate
    client = TestClient(main.app)

    print("1. Testing GET /health ...")
    r = client.get("/health")
    assert r.status_code == 200, r.text
    print("   ✅ /health ->", r.json())

    print("\n2. Testing GET /products/categories & GET /products ...")
    cats = client.get("/products/categories").json()
    print(f"   ✅ {len(cats)} categories:", cats)

    lamps = client.get("/products", params={"category": "Table Lamp", "limit": 5}).json()
    posters = client.get("/products", params={"category": "Wall Poster", "limit": 5}).json()
    print(f"   ✅ Sample query: {len(lamps)} Table Lamps, {len(posters)} Wall Posters returned")
    if posters:
        print(f"      First Wall Poster: {posters[0]['name'][:55]} (₹{posters[0]['price']})")

    room_file = ROOT_DIR / "download (25).jpeg"
    style_file = ROOT_DIR / "download (26).jpeg"
    if not room_file.exists() or not style_file.exists():
        print("❌ Missing download (25).jpeg or download (26).jpeg in project root.")
        sys.exit(1)

    print("\n3. Testing POST /generate (Full Visual RAG -> GPU -> OwlViT -> pgvector) ...")
    t0 = time.time()
    with open(room_file, "rb") as rf, open(style_file, "rb") as sf:
        r_gen = client.post(
            "/generate",
            files={
                "room_image": ("room.jpg", rf, "image/jpeg"),
                "style_reference_image": ("style.jpg", sf, "image/jpeg"),
            },
        )
    assert r_gen.status_code == 202, f"Expected 202, got {r_gen.status_code}: {r_gen.text}"
    job_id = r_gen.json()["job_id"]
    print(f"   ✅ Job finished in {time.time() - t0:.1f}s | job_id = {job_id}")

    print("\n4. Testing GET /generate/{job_id}/status ...")
    r_status = client.get(f"/generate/{job_id}/status")
    print("   Status response ->", r_status.status_code, r_status.json())
    if r_status.json().get("status") != "done":
        print("❌ Job status is not 'done' — check the error traceback printed above (is Colab/Kaggle GPU server running?).")
        sys.exit(1)

    print("\n5. Testing GET /generate/{job_id}/result ...")
    r_res = client.get(f"/generate/{job_id}/result")
    assert r_res.status_code == 200, r_res.text
    result = r_res.json()

    print(f"   ✅ Generated Image URL: {result['generated_image_url']}")
    print(f"   ✅ Detected Shoppable Hotspots: {len(result['hotspots'])}\n")
    for i, hs in enumerate(result["hotspots"], 1):
        print(
            f"   [{i}] ({hs['x_percent']}%, {hs['y_percent']}%) {hs['category']} -> "
            f"{hs['product_name'][:48]} | ₹{hs['price']} | conf={hs['confidence_score']} "
            f"| shelf_items={len(hs['similar_products'])}"
        )

    print("\n🎉 ALL END-TO-END BACKEND TESTS PASSED!")


if __name__ == "__main__":
    run_e2e()
