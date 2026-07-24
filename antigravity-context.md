 # Project Context — Pinspo (Pinterest-Style AI Room Visualizer)

This file is the single source of truth for any AI agent (Antigravity) working on this codebase. Read this before generating or modifying any code.

---

## 1. What This Product Does

A user uploads a photo of their own room/desk and a style reference image (inspired by Pinterest). The app generates an AI-styled visualization of their space in that aesthetic. The generated image has clickable hotspots on detected furniture/decor items — clicking one shows a horizontal scrollable row of similar real products the user can buy. A separate catalogue page lets users browse all available products directly, with category filters.

**Core value prop:** "See your room, styled — then shop exactly what's in it."

---

## 2. Team & Roles

- **Frontend Developer** — owns all UI: pages, components, animations, hotspot rendering, upload flow
- **Backend + AI Developer (Person B)** — shared pool with Person C, not strictly split by layer
- **Backend + AI Developer (Person C)** — same as above; whoever's free next picks up the next task in the queue
- Both backend/AI developers cover: FastAPI routes, Postgres schema, job queue, AI generation pipeline, object detection, product matching. Default split leans one toward backend/API, one toward the AI pipeline, but this flexes week to week.

---

## 3. Pages (4 total)

1. **Home** — clean, sleek, "cool summer" aesthetic landing page. Full-bleed pinned hero image with Ken Burns zoom, scroll-driven zoom/darken/fade effects, live functional hotspot demo directly in the hero (real clickable dots + product cards, not a screenshot). Scroll-triggered reveal sections below: "how it works" 3-step cards, horizontal-scrolling transformation gallery with scroll-snap focus effect.
2. **Visualize (Upload + Generate)** — two large, premium visual upload panels side by side ("Your room" / "Your style inspiration"), NOT basic dropzone boxes — full-size image previews once uploaded, not thumbnails. A "Look for similar products" CTA activates once both images are present.
3. **Result** — has a loading state (while Grounding DINO detection runs on the generated image) and a loaded state (pulsing hotspot dots on the generated image; clicking one shows a horizontal scrollable product row below the image). **Confirmed behavior: only one active product row at a time — clicking a new hotspot replaces the row, never stacks.**
4. **Catalogue** — browsable grid of all products in the database. **Confirmed: includes category filters** (pill-style buttons, e.g. Lamps, Chairs, Rugs, Wall Art, Storage).

---

## 4. Design Direction

- Aesthetic: clean, sleek, bright, airy — "cool summer" feeling (not warm/orange, not dark/moody)
- Palette actually locked in for the current hero mockup: the "Sunrise Glow" swatch — `#FF9A8B` (coral), `#FFC3A0` (peach), `#FECF6A` (butter yellow), `#A1E3FF` (sky blue) — used as a gradient blend across hero vignette, gallery section background, buttons, and hotspots. NOTE: this leans warm-to-cool blended, not purely cool — confirm final palette choice with the team before locking it into the production build, since earlier direction explicitly asked for "cool summer colors not orange."
- Typography: clean modern sans-serif, confident headlines, not oversized/shouty
- UI style: rounded corners, soft shadows, generous white space, light backgrounds as the base
- Product cards, buttons, and hotspots should be visually consistent across every page (same rounded-corner/shadow language)

---

## 5. Full Technical Pipeline

```
User uploads room photo + style reference image
        ↓
Backend queues an async generation job (job_id returned immediately)
        ↓
AI PIPELINE:
  1. ControlNet (depth or canny map) preserves room geometry
  2. IP-Adapter extracts style features from the reference image
  3. Stable Diffusion 1.5 generates the styled room image
        ↓
Frontend polls job status until "done", then shows generated image
        ↓
DETECTION PIPELINE:
  4. Grounding DINO detects objects in the generated image (open-vocabulary,
     text-prompted, returns bounding boxes + labels + confidence scores)
  5. Each detected object is cropped from the image
  6. CLIP generates an embedding for each crop
  7. pgvector runs nearest-neighbor similarity search against the product
     catalog's pre-computed embeddings
  8. Best-matching product_id is stored per hotspot, bounding box converted
     to x_percent/y_percent for frontend rendering
        ↓
Frontend renders hotspots on the image; click → shows matched product(s)
in the horizontal scroll row
```

---

## 6. Tech Stack

| Layer | Technology | Notes |
|---|---|---|
| Frontend | React, TypeScript, Tailwind CSS | |
| Backend | FastAPI, PostgreSQL, SQLModel/SQLAlchemy | |
| Async jobs | Arq or Celery+Redis | For long-running AI generation, non-blocking |
| Vector search | pgvector (Postgres extension) | Stores CLIP embeddings, cosine similarity search |
| Image generation | Stable Diffusion 1.5 + ControlNet + IP-Adapter (Hugging Face Diffusers) | `h94/IP-Adapter`, weight `ip-adapter_sd15.bin` (test `ip-adapter-plus_sd15.bin` too) |
| Object detection | Grounding DINO (`IDEA-Research/grounding-dino-tiny` via `transformers`) | Open-vocabulary, text-prompted |
| Embeddings | CLIP (via `transformers`) | For both product images and detected crops |
| Image storage | AWS S3 | Presigned URLs for direct client upload |
| Auth | AWS Cognito | Reused pattern from a prior project |
| Deployment — frontend | AWS S3 + CloudFront (or Amplify) | |
| Deployment — backend | AWS EC2 (t2/t3.micro, free-tier eligible) or ECS Fargate | |
| Deployment — database | AWS RDS PostgreSQL (with pgvector enabled) | |
| AI compute (Phase 1) | Google Colab / Kaggle free GPU tier | AWS has no free-tier GPU; keep AI compute off AWS until Phase 2 funding |
| Development tool | Google Antigravity | Agent-first IDE, used by all 3 team members |

---

## 7. Product Catalog

- Manually curated via Amazon Associates + SiteStripe (Amazon's Product Advertising API is deprecated as of May 2026 and requires 10 qualifying sales/30 days to access anyway — not viable pre-launch)
- Target: ~20 products per category, spanning multiple aesthetic styles (minimalist, boho, dark academia, industrial, etc.) — catalog *style diversity* is the main lever for match quality, since pgvector can only return the closest available match, not a perfect one
- Each product record: name, category, image_url, price, affiliate buy_link, style tags, CLIP embedding (generated once at catalog seed time, not per-request)

---

## 8. API Contract (Locked — Do Not Change Without Team Agreement)

```
POST /generate
  body: { room_image: file, style_reference_image: file }
  returns: { job_id }

GET /generate/{job_id}/status
  returns: { status: "processing" | "done" | "failed", generated_image_url? }

GET /generate/{job_id}/result
  returns: {
    generated_image_url: string,
    hotspots: [
      { x_percent, y_percent, product_id, product_name, product_image_url,
        buy_link, confidence_score }
    ]
  }
```

Frontend should be built against this contract using mocked responses where the real backend isn't ready yet — this lets frontend work proceed in parallel with backend/AI work.

---

## 9. Build Order / Milestones

1. **Validate AI generation quality** (no infra, Colab/Kaggle only) — before building anything else, confirm the ControlNet + IP-Adapter output actually looks good enough to build a product around
2. **Backend + Frontend shells in parallel** — backend builds upload/job endpoints + manual product catalog; frontend builds against the mocked API contract
3. **Wire the real AI pipeline into the backend** — frontend switches from mocked to real data; hotspots still manually placed at this stage
4. **Automate hotspot detection** — Grounding DINO + CLIP + pgvector replace manual hotspot placement; this is the long pole, budget the most time here, expect early results to be rough
5. **Pinterest OAuth login** — replaces manual style-reference upload with real Pinterest integration; lowest priority, do last

---

## 10. Known Constraints / Things to Watch

- AWS free tier does NOT cover GPU instances — do not attempt to run the diffusion model on AWS until Phase 2 has real budget
- Amazon PA-API is deprecated (May 2026) and gated behind a sales threshold — manual SiteStripe curation is the only viable catalog approach pre-launch
- Grounding DINO's output quality depends heavily on prompt wording — test multiple phrasings (specific category lists outperform vague terms like "decor")
- Catalog match quality is bounded by catalog diversity, not by the embedding/search tech — this is a content problem, not an engineering one
- Team members are juggling college/internship commitments — do not assume full-time availability; milestone 4 (detection) realistically takes the longest and should not be rushed
