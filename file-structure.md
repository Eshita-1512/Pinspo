# File Structure — Aura

This describes the proposed repo layout. One shared repo, three top-level folders matching the three work areas (frontend, backend, AI), plus shared docs.

```
aura/
├── README.md                      # Quick project overview + setup instructions
├── antigravity-context.md         # Full project context (paste into Antigravity)
├── docs/
│   ├── ui-overview.md             # Page-by-page UI specs (for Stitch / design reference)
│   ├── api-contract.md            # The locked API contract (source of truth, keep in sync with backend/routes)
│   └── team-kickoff-plan.md       # Roles, research checklist, milestones
│
├── frontend/
│   ├── package.json
│   ├── tsconfig.json
│   ├── tailwind.config.js
│   ├── public/
│   │   └── (static assets: favicon, fonts if any)
│   └── src/
│       ├── main.tsx
│       ├── App.tsx
│       ├── pages/
│       │   ├── Home.tsx           # Page 1 — landing, hero, scroll sections
│       │   ├── Visualize.tsx      # Page 2 — dual upload + generate CTA
│       │   ├── Result.tsx         # Page 3 — hotspots + horizontal product row (loading + loaded states)
│       │   └── Catalogue.tsx      # Page 4 — product grid + filters
│       ├── components/
│       │   ├── UploadPanel.tsx    # Large visual upload panel (used twice on Visualize)
│       │   ├── HotspotDot.tsx     # Pulsing hotspot marker
│       │   ├── ProductCard.tsx    # Reused in Result's horizontal row AND Catalogue grid
│       │   ├── PrimaryButton.tsx  # Shared CTA button style
│       │   ├── NavBar.tsx
│       │   └── CategoryFilter.tsx # Pill filter row, used on Catalogue
│       ├── hooks/
│       │   ├── useGenerationJob.ts # Polling logic for job status (ties to API contract)
│       │   └── useHotspotFocus.ts  # Active-hotspot state (replace-not-stack logic)
│       ├── lib/
│       │   └── api.ts             # All fetch calls to backend, matches api-contract.md
│       └── styles/
│           └── globals.css        # Tailwind base + any custom theme tokens (color palette)
│
├── backend/
│   ├── requirements.txt
│   ├── main.py                    # FastAPI app entrypoint
│   ├── routes/
│   │   ├── generate.py            # POST /generate, GET /generate/{job_id}/status, /result
│   │   ├── products.py            # Catalogue CRUD + filter endpoints
│   │   └── auth.py                # Cognito-backed auth routes (if/when added)
│   ├── models/
│   │   ├── product.py             # SQLModel/SQLAlchemy schema: products table (incl. embedding column)
│   │   ├── hotspot.py             # Hotspot schema: x_percent, y_percent, product_id, confidence_score
│   │   └── job.py                 # Generation job schema: status, image URLs
│   ├── services/
│   │   ├── storage.py             # S3 presigned URL generation
│   │   ├── job_queue.py           # Arq/Celery job dispatch + polling logic
│   │   ├── ai_client.py           # Calls out to the AI pipeline (Colab/Kaggle endpoint or later a dedicated service)
│   │   └── product_matching.py    # pgvector similarity search logic
│   ├── db/
│   │   ├── database.py            # Postgres connection setup
│   │   └── migrations/            # Alembic migrations (schema changes over time)
│   └── scripts/
│       └── seed_catalog.py        # One-time batch script: reads product spreadsheet, downloads
│                                   # images, generates CLIP embeddings, inserts into DB
│
├── ai-pipeline/
│   ├── requirements.txt
│   ├── generation/
│   │   ├── controlnet_pipeline.py # ControlNet + IP-Adapter + SD1.5 setup and inference function
│   │   └── preprocessors.py       # Depth map / canny map generation from room photo
│   ├── detection/
│   │   ├── grounding_dino.py      # Object detection wrapper — takes generated image, returns boxes+labels
│   │   └── prompt_config.py       # The text-prompt category list fed to Grounding DINO (tune this often)
│   ├── embeddings/
│   │   └── clip_embed.py          # Shared CLIP embedding function, used by both product seeding
│                                   # and live detection-crop embedding
│   ├── notebooks/
│   │   └── validation_test.ipynb  # The Milestone 1 quality-test notebook (Colab/Kaggle)
│   └── service.py                 # Thin wrapper exposing generation+detection as a callable
│                                   # endpoint the backend can hit
│
└── data/
    └── product-catalog-seed.csv   # The manually curated spreadsheet (name, category, image_url,
                                    # price, buy_link, style_tags) before it's loaded into Postgres
```

---

## Why it's organized this way

- **`frontend/`, `backend/`, `ai-pipeline/` map directly to the three work areas** — so whoever's picking up a task knows exactly which folder they're working in, no ambiguity
- **`docs/` sits outside all three** — it's shared reference material (the API contract, UI specs, plans) that all three areas need to check against, so it doesn't belong to any one person
- **`backend/services/ai_client.py` is the bridge** — this is the one file that actually calls out to whatever's running in `ai-pipeline/`, whether that's a Colab notebook exposed via a tunnel (Phase 1) or a real deployed service later. Everything else in backend doesn't need to know how AI generation works internally, just that this one function returns a result
- **`ai-pipeline/notebooks/` is separated from the reusable code** — the validation test notebook is throwaway/exploratory, while `generation/`, `detection/`, and `embeddings/` are the actual reusable functions that get called in production — keeping them apart avoids notebook-only code accidentally becoming a dependency
- **`backend/scripts/seed_catalog.py`** is what turns the manually-curated spreadsheet in `data/` into real database rows with embeddings — this is the one-time (or occasional) batch job, not something that runs per-request
- **`components/ProductCard.tsx`** is deliberately shared between Result's horizontal row and the Catalogue grid, since both display the same kind of data — one component, two usage contexts, keeps styling consistent without duplicating code

## A note on using this with Antigravity

When starting a new coding session, point Antigravity at both `antigravity-context.md` (what the product does, tech choices, constraints) and this file (where things go) before asking it to scaffold anything — that combination gives it enough grounding to generate code that lands in the right folder with the right assumptions, instead of guessing a generic structure.
