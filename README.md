# Pinspo: Multimodal Visual RAG Room Visualizer and Shoppable Lookbook

> **"See your space, styled in your Pinterest aesthetic, then shop every real piece inside it."**

Pinspo bridges the gap between **AI interior restyling** and **real-world e-commerce**. Generic AI image editors hallucinate imaginary furniture that users cannot actually buy, and they frequently warp the user's existing room layout. Pinspo solves both problems with an end-to-end **Multimodal Visual RAG and Spatial Hotspot Grounding** architecture: upload a photo of your desk or room alongside any Pinterest inspiration photo, and Pinspo restyles *your actual space* while linking every generated lamp, floating shelf, wall frame, and desk accessory to **real, purchasable products** (with live prices in INR and direct buy links) indexed in `PostgreSQL + pgvector`.

---

## The Engineering Journey: Models Tried, Dead Ends Hit, and Architectural Pivots

Pinspo did not start with its final architecture. Every component in the current pipeline exists because a simpler approach broke in a specific, measurable way. Below is the chronological log of what we built, what failed, and why we pivoted at each stage.

```mermaid
flowchart LR
    P1["Phase 1\nInstructPix2Pix &\nSD 1.5 + Depth ControlNet\n(Melted desks / frozen air)"] --> P2["Phase 2\nRealistic Vision SD 1.5 +\nCanny + IP-Adapter + SegFormer\n(Garden bleed & ghosted laptops)"]
    P2 --> P3["Phase 3\nFlorence-2 & Qwen2-VL-2B\nto Gemini VLM + pgvector RAG\n(Solved 77-token & VLM loops)"]
    P3 --> P4["Phase 4\nColab / Kaggle / Lightning / HF\nto Modal Serverless L40S\n(Zero-idle-cost 48GB GPU)"]
    P4 --> P5["Phase 5\nQwen-Image-Edit-2511 (20B)\nSingle-Latent + RAG Decoupling\n(Eliminated reference leakage)"]
    P5 --> P6["Phase 6\nOwlViT to 2D Surface Grounding\n+ Hybrid CLIP + IoU Dedup\n(3 hotspots to 15 hotspots)"]
```

### Phase 1: Naive Image-to-Image (`InstructPix2Pix` and `SD 1.5 + Depth ControlNet`)
- **What we tried first:** We started with `InstructPix2Pix` for instruction-based room editing, followed by `Stable Diffusion 1.5` conditioned on `Intel/dpt-large` and `lllyasviel/sd-controlnet-depth` (`conditioning_scale=1.5`) with conservative negative prompts (`"no extra furniture, no extra objects"`).
- **What went wrong:**
  - `InstructPix2Pix` had no geometric conditioning. It changed wall colors arbitrarily, shrunk or warped the desk, and hallucinated deformed lamps.
  - `Depth ControlNet` at high weight had the opposite failure mode: it froze empty space. Because an empty wall and an empty tabletop have flat depth gradients, Depth ControlNet actively prevented new 3D objects (tall lamps, stacked books, organizers) from protruding out of those flat planes.

### Phase 2: Controlled `SD 1.5` (`Realistic Vision v5.1` + `Canny ControlNet` + `IP-Adapter Plus` + `SegFormer`) and Abandoned Compositing Experiments
- **What we tried next:** We moved to `SG161222/Realistic_Vision_V5.1_noVAE` + `sd-controlnet-canny` + `h94/IP-Adapter` (`ip-adapter-plus_sd15.bin` to inject the Pinterest photo's visual style) + `nvidia/segformer-b2-finetuned-ade-512-512` (ADE20K semantic segmentation) to composite the user's original `chair` and `floor` back onto the final image.
- **Wrong paths and subtle bugs uncovered:**
  1. **The IP-Adapter "Garden" Problem:** Whenever a Pinterest reference contained even one potted plant, `ip-adapter-plus_sd15.bin`'s 16 visual patch tokens bled greenery attention into *every* cylindrical object on the desk, turning pen cups and organizers into rows of 4 to 5 flowerpots with zero study books.
  2. **Abandoned Dead End 1 (Rectangular Slot Inpainting):** To control placement, we tried generating 5 isolated rectangular inpaint masks on the desk and wall. The output looked like disconnected stickers with visible Gaussian-feather halos. We dropped this immediately.
  3. **Abandoned Dead End 2 (Raw E-Commerce Cutout Compositing):** We tested cutting out product PNGs from catalog thumbnails and pasting them onto the room. E-commerce thumbnails had incompatible camera perspectives, harsh white studio lighting, and promotional text overlays. We scrapped this in favor of generative Visual RAG.
  4. **SegFormer `"cabinet"` Mask Leak and `64px` Tensor Crash:** ADE20K frequently misclassified wooden desk tabletops as `"cabinet"`. Including `"cabinet"` in our protected classes pasted the empty original tabletop right back over newly generated laptops. We also hit UNet and ControlNet skip-connection shape crashes on portrait dimensions like `536x960` (divisible by 8, not 64), which required strict multiple-of-64 aspect scaling.
  5. **Canny `(0,0,0)` Zero-Edge Suppression and Ghosted Objects:** To allow new items on the desk, we erased Canny edges inside the tabletop mask to black `(0,0,0)` and stopped ControlNet at `control_guidance_end=0.60`. Instead of freeing the tabletop, `sd-controlnet-canny` interpreted black `(0,0,0)` pixels as **"enforce an edgeless, flat surface here"** for the first 60% of steps. That left only the final 40% refinement steps to draw a laptop, resulting in blurry, half-transparent "ghost" objects. Even after writing a custom PyTorch forward hook (`masked_controlnet`) to zero ControlNet residual feature maps inside the staging zone alongside quadratic lighting-plane clutter wiping (and briefly testing `SDXL`, which hit T4 VRAM limits and produced degraded textures), **an 860M-parameter 2023 `SD 1.5` UNet with a 77-token CLIP limit fundamentally lacked 3D spatial physics** (for example, drawing lamp poles straight through floating boxes).

### Phase 3: Replacing `IP-Adapter` Guesswork with VLM Scene Deconstruction and `pgvector` Visual RAG
- **Why we pivoted:** Instead of feeding raw reference pixels into `IP-Adapter` and hoping SD guessed the shapes of lamps and organizers, we needed a Vision-Language Model (VLM) to explicitly extract every distinct item, material, and spatial zone from the reference image, then ground those items against **real buyable catalog products** before generation.
- **VLM models tested and rejected:**
  - **`Florence-2-base-ft`:** Fast, bit lacked fine-grained interior vocabulary. It labeled stationery pen holders as 9 separate `"coffee cup"` boxes and returned generic 1-word labels.
  - **`Qwen2-VL-2B-Instruct`:** Could not run locally alongside Postgres and the OS inside 15.4 GB CPU RAM (~1.1 GB free physical RAM), and running it alongside SD on a 15 GB Colab T4 required unloading and reloading pipelines (106s latency) while suffering greedy JSON repetition loops (`"desk mat"` repeated 18 times).
  - **Final Choice (Dual-Image `Gemini Flash` with Structured Outputs):** Uses a `gemini-3.5-flash-lite` to `gemini-2.5-flash` fallback chain to analyze **both** the user's room photo (capturing true desk material and color so white desks are not overwritten by oak prompts) and the Pinterest reference in ~2.5s, returning schema-validated JSON.
- **Catalog Expansion and Hybrid CLIP Seeding:** Our initial manual Amazon India CSV (82 items) was too sparse for dense retrieval, so we merged it with an IKEA India Home Decor dataset (`crawlfeeds/IKEA-Home-Decor-Furniture-Dataset`, filtered to INR decor SKUs) for **383 real buyable products** indexed in `PostgreSQL 17 + pgvector` using **L2-normalized 512-dim Hybrid CLIP embeddings** (`0.75 * studio_image_emb + 0.25 * text_metadata_emb`).

### Phase 4: The GPU Infrastructure Gauntlet (`Colab` to `Kaggle` to `Lightning AI` to `HF Spaces` to `Modal`)
Finding reliable, zero-cost GPU compute for heavy diffusion models was one of our biggest practical hurdles:
1. **Google Colab Free T4 + `ngrok`:** Worked for early prototypes (`Pinspo_Colab_Server.ipynb` is still kept in `ai-pipeline/colab/` as a portable fallback), bit frequent session timeouts and rotating tunnel URLs broke full-stack testing.
2. **Kaggle Notebooks (`T4 x2`):** Hit 1,700+ user queues during peak weekend runs.
3. **Lightning AI Studios:** Burned through all 15 free credits just installing heavy CUDA and `diffusers` dependencies before serving requests.
4. **Hugging Face Spaces:** Hosting custom Gradio or Docker ZeroGPU Spaces required a paid PRO subscription, while Gemini's native image-generation API endpoints had `0` free-tier quota (`429 RESOURCE_EXHAUSTED`) without billing.
5. **Final Solution (Serverless `Modal` on `NVIDIA L40S 48GB GPU`):** Using Modal's `$30/month` free Starter compute credits with a strict **`$0` out-of-pocket Spend Limit**, weights baked directly into the free container `modal.Image` (**`$0` persistent `modal.Volume` storage charges**), `max_containers=1`, and `scaledown_window=60` (`$0.00/hr` when idle) gave us a permanent HTTPS endpoint capable of running a **20-billion-parameter** editor at `<$0.01` of free credit per generation.

### Phase 5: Upgrading to `Qwen-Image-Edit-2511 (20B)` and Solving Multi-Image Cross-Attention Leakage
- **The Upgrade:** With 48 GB VRAM on Modal L40S, we replaced `SD 1.5` (`0.86B`) with **`ovedrive/Qwen-Image-Edit-2511-4bit`**, a selective 4-bit NF4 quantization of Alibaba's **20B Multimodal Diffusion Transformer (`Qwen2.5-VL` + `MMDiT`)** that retains sensitive attention layers in `bfloat16`.
- **The Multi-Image Leakage Bug We Hit:** On our very first multi-image run (`image=[room_img, style_img]`), when the user's desk and the reference desk happened to face the *same* angle, the output looked great. When we tested a room where the user's desk faced the **opposite** direction (drawers on left, boucle chair with a fringed blanket on right), the output was an almost exact copy of the **reference image**. Passing `style_img`'s raw VAE latents alongside a prompt describing `style_img`'s items caused MMDiT cross-attention to latch onto `style_img`'s spatial tokens instead of editing `room_img`.
- **The Architectural Fix:** We **decoupled** the two images, feeding **only `room_img`'s pixels** into `Qwen-Image-Edit-2511` while passing `style_img` exclusively through our **VLM + `pgvector` Visual RAG prompt**. Because `style_img`'s pixels never enter the VAE latent stream, copying the reference room's layout is mathematically impossible: the 20B model preserves 100% of the user's desk, drawers, chair, throw blanket, curtains, and wood floor while restyling the desk surface, wall art, and warm lighting in place.

### Phase 6: Hotspot Detection and Coordinate Alignment (`3 Hotspots` to `15 Hotspots`)
- **What went wrong first:**
  1. **Zero-Shot `OwlViT` Mislabeling:** `google/owlvit-base-patch32` missed floating wall shelves and misclassified closed laptops as `"Pen Holder"`.
  2. **Pure Image-Crop CLIP Mismatches:** Cropping a warm-lit white desk lamp against a dark corner wall matched a dark-background Amazon thumbnail of an under-cabinet magnetic LED strip instead of a study lamp.
  3. **Portrait CSS Letterbox Drift:** Rendering portrait room images with `max-h-[680px] object-contain` inside a wide `896px` `<div>` added horizontal letterbox bars while `left: x%` was computed against the wide outer box, pushing dots sideways off the objects.
  4. **The "Always 3 Hotspots" Bottleneck:** Our first deduplicator enforced `1` item per category, `12%` minimum spacing, and `max(IoU, containment_ratio) > 0.60`. Any clock, plant, or candle sitting *on* a floating wall shelf had `100%` box containment inside the shelf's box, silently deleting every accessory on shelves and desk mats.
- **Final Solution:**
  - Switched primary hotspot localization to **Gemini Flash native 2D spatial grounding** (`box_2d` for cropping plus on-surface `point_2d` so L-shaped lamp dots sit on the lampshade rather than empty air, keeping `OwlViT` as an automatic offline fallback).
  - Switched crop matching to **Hybrid CLIP vectors** (`60%` visual crop embedding + `40%` visual description embedding).
  - Replaced box containment and category caps with **same-category IoU (`> 0.65`)** and `4.2%` point spacing (jumping from 3 hotspots to **10 to 15 distinct shoppable hotspots per generated room**), rendered inside a shrink-wrapped `relative inline-block` stage in React so coordinates lock 1:1 to image pixels at any screen size.

---

## Final System Architecture

```mermaid
flowchart TD
    subgraph Client["Frontend (React 18 + TypeScript + Vite + Tailwind)"]
        UI1["Home (60fps Spring-Damped Cursor Mesh Hero)"]
        UI2["Design Studio (Dual Upload + Inline Result)"]
        UI3["Hover-to-Shop Hotspots & Horizontal Similar-Item Shelf"]
        UI4["Filterable 383-SKU Product Catalogue"]
    end

    subgraph Backend["FastAPI Backend & Visual RAG Engine"]
        API["Async Job API (/generate, /status, /result, /products)"]
        VLM["1. Dual-Image Scene & Style Deconstruction (Gemini Flash Structured JSON)"]
        RAG["2. Visual RAG Retrieval (CLIP ViT-B/32 + PostgreSQL pgvector)"]
        PROMPT["3. Single-Latent Room-Preserving Prompt Builder"]
        DET["5. 2D Spatial Hotspot Grounding (box_2d + On-Surface point_2d + Same-Cat IoU)"]
        MATCH["6. Hybrid Crop (60%) + Text (40%) CLIP Vector Matching"]
    end

    subgraph GPU["Serverless GPU Compute (Modal: NVIDIA L40S 48GB)"]
        QWEN["4. Qwen-Image-Edit-2511 (20B Multimodal DiT, Selective NF4)"]
    end

    subgraph DB["Vector Database (Docker PostgreSQL 17 + pgvector)"]
        PG[("383 Seeded IKEA & Amazon India SKUs\n512-dim Hybrid CLIP Embeddings")]
    end

    UI2 -->|"Multipart: room_image + style_reference_image"| API
    API --> VLM
    VLM -->|"Room materials + reference items + lighting"| RAG
    RAG <-->|"Cosine distance (<=>)"| PG
    RAG --> PROMPT
    PROMPT -->|"ONLY room_image pixels + RAG edit instruction"| QWEN
    QWEN -->|"In-place restyled room PNG"| DET
    DET -->|"Object crops + visual descriptions"| MATCH
    MATCH <-->|"Top-1 match + Top-6 similar shelf"| PG
    MATCH -->|"x_percent, y_percent, buy_link, similar_products"| UI3
    UI4 <-->|"Category filter, search & sort"| API
```

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 18, TypeScript, Vite 6, Tailwind CSS, React Router v6, Lucide Icons |
| **Backend API** | FastAPI, SQLModel / SQLAlchemy, Pydantic v2, Async Background Workers |
| **Vector Database** | PostgreSQL 17, `pgvector` (`Vector(512)` cosine distance search), Docker |
| **Generative AI (GPU)** | `ovedrive/Qwen-Image-Edit-2511-4bit` (20B MMDiT, selective NF4 via `diffusers` and `bitsandbytes`) on **Modal Serverless L40S (48GB)** *(plus portable Colab/Kaggle T4 fallback in `ai-pipeline/colab/`)* |
| **Vision and Embeddings** | `openai/clip-vit-base-patch32` (512-dim hybrid image+text embeddings), Gemini Flash (`google-genai` structured outputs and 2D spatial grounding), `google/owlvit-base-patch32` (offline fallback) |

---

## Repository Structure

```text
Pinspo/
├── ai-pipeline/
│   ├── modal_app.py                  # Serverless 20B Qwen-Image-Edit-2511 GPU endpoint on Modal (L40S)
│   ├── detection/
│   │   ├── reference_describer.py    # Dual-image VLM room + Pinterest reference analyzer
│   │   └── grounding_dino.py         # Exhaustive 2D hotspot detector (Gemini box_2d/point_2d + OwlViT fallback)
│   ├── embeddings/
│   │   └── clip_embed.py             # Image, text, and weighted hybrid 512-dim CLIP embeddings
│   └── colab/
│       ├── pinspo_colab_server.py    # Optional free-tier Colab/Kaggle T4 server (SD 1.5 + Masked ControlNet)
│       ├── Pinspo_Colab_Server.ipynb # Synchronized notebook mirror
│       └── test_colab.py             # CLI health and generation test client
│
├── backend/
│   ├── main.py                       # FastAPI entrypoint, CORS, static /uploads mount
│   ├── .env.example                  # Environment variable template
│   ├── db/
│   │   └── database.py               # SQLModel engine and session dependency
│   ├── models/
│   │   ├── product.py                # Product table with pgvector Vector(512) column
│   │   ├── job.py                    # Async generation job state and image URLs
│   │   └── hotspot.py                # Detected (x_percent, y_percent) hotspot linked to Product
│   ├── routes/
│   │   ├── generate.py               # POST /generate, GET /generate/{id}/status, GET /generate/{id}/result
│   │   └── products.py               # GET /products, GET /products/categories
│   ├── services/
│   │   ├── ai_client.py              # Single-latent Visual RAG prompt builder and Modal GPU HTTP client
│   │   ├── job_queue.py              # End-to-end 4-step background generation and IoU hotspot worker
│   │   └── product_matching.py       # Category normalization and pgvector cosine similarity queries
│   └── scripts/
│       ├── init_db.py                # Enables pgvector extension and creates tables
│       ├── seed_catalog.py           # Idempotent seeder (82 Amazon India CSV + 301 IKEA India HF rows)
│       └── test_e2e.py               # Full end-to-end API + RAG + GPU + hotspot integration test
│
├── frontend/
│   ├── index.html
│   ├── tailwind.config.js
│   └── src/
│       ├── pages/                    # Home.tsx, Visualize.tsx (inline Studio), Result.tsx, Catalogue.tsx
│       ├── components/               # NavBar, UploadPanel, HotspotDot, ProductCard, CategoryFilter, PrimaryButton
│       ├── hooks/                    # useGenerationJob.ts (polling), useHotspotFocus.ts (hover shelf)
│       ├── lib/api.ts                # Typed REST client and INR currency formatter
│       └── styles/globals.css        # 6-color meadow palette tokens and animated cursor-reactive mesh gradient
│
└── docs/
    ├── api-contract.md               # Locked frontend-backend REST contract
    └── pinspo-deep-dive-guide.md     # Architectural deep-dive notes
```

---

## Local Setup and Deployment

### 1. Start PostgreSQL 17 + `pgvector` (Docker)

```bash
docker run -d \
  --name pinspo-db \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_PASSWORD=postgres \
  -e POSTGRES_DB=pinspo \
  -p 5433:5432 \
  pgvector/pgvector:pg17
```

### 2. Backend Virtualenv and Catalog Seeding

```powershell
cd backend
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt

copy .env.example .env
# Add your GEMINI_API_KEY in backend/.env

python -m scripts.init_db
python -m scripts.seed_catalog
```

### 3. Deploy the Serverless 20B GPU Server on Modal

```powershell
.\backend\venv\Scripts\modal.exe setup
.\backend\venv\Scripts\modal.exe deploy ai-pipeline/modal_app.py
```

Paste the deployed `https://...modal.run` URL into `backend/.env` as `MODAL_API_URL`.
- **Zero-surprise billing design:** Weights are baked into the container `modal.Image` (`$0` Volume storage fees), `max_containers=1`, and `scaledown_window=60` shuts down GPU billing 60s after inference (`$0.00/hr` when idle).

### 4. Launch Backend and Frontend

**Terminal 1: FastAPI (`http://localhost:8000`)**
```powershell
cd backend
.\venv\Scripts\uvicorn.exe main:app --reload --port 8000
```

**Terminal 2: React + Vite (`http://localhost:5173`)**
```powershell
cd frontend
npm install
npm run dev
```

---

## API Contract

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/generate` | `multipart/form-data` (`room_image`, `style_reference_image`), returns `202` `{"job_id": "..."}` |
| `GET` | `/generate/{job_id}/status` | Polls job state: `{"status": "processing" \| "done" \| "failed", "generated_image_url": "..."}` |
| `GET` | `/generate/{job_id}/result` | Returns `generated_image_url` + `hotspots[]` (`x_percent`, `y_percent`, matched product details, `buy_link`, and `similar_products[]`) |
| `GET` | `/products` | Lists catalog products (`?category=Table Lamp&limit=100&offset=0`) |
| `GET` | `/products/categories` | Lists canonical categories for Catalogue pill filters |

---

## Future Refinements and Roadmap

- **Speed Optimization on L40S (`4-Step Lightning LoRA` and Full VRAM Residency):** Reduce 24-step `Qwen-Image-Edit-2511` generation time from ~45s down to ~6 to 8s by keeping NF4 modules pinned on 48 GB VRAM without CPU offload and testing distilled step adapters.
- **Denser Direct-Affiliate Catalog:** Expand beyond the 383 Amazon and IKEA India seed items to 2,000+ curated Indian home-decor SKUs across lighting, textiles, wall art, and ergonomic desk gear.
- **Interactive Mask and Lock Brush in Studio:** Let users optionally brush-lock specific personal items on their desk (such as their own monitor or a keepsake) that they want preserved during restyling.
