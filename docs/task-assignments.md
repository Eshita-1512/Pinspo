# Pinspo Task Assignments (Phase-Wise)

This is the consolidated, phase-by-phase checklist of responsibilities for all three team members.

## Phase 1: The "Study Table" Prototype (Now – End of August)
**Goal:** A working prototype focused on a "Study Table" room generation with hotspots driven by real vector search.

### Person A (Frontend)
- [ ] Build the barebones `Visualize` page (upload two images).
- [ ] Build the barebones `Result` page to show the image + simple hotspot dots.
- [ ] (Skip the complex Home Page animations for now).

### Person B (Backend & Generation - YOU)
- [ ] Initialize FastAPI backend.
- [ ] Create PostgreSQL database (with `pgvector` extension enabled).
- [ ] Setup local image storage for development.
- [ ] Build the `POST /generate` and `GET /generate/{job_id}/status` API endpoints.
- [ ] Build the Colab script to poll the DB for pending jobs.
- [ ] Run ControlNet + IP-Adapter generation in Colab and upload the resulting image back to the DB.

### Person C (AI Detection ONLY)
- [ ] Create a manual CSV catalog of ~10-20 study desk items (lamp, monitor stand, pen holder).
- [ ] Generate CLIP embeddings for these items and insert them into the `pgvector` database.
- [ ] Setup Grounding DINO to detect objects and use vector search to match them to the DB.

---

## Phase 2: Expanding Categories & Data Wiring (September)
**Goal:** Expand from just study tables to full rooms, and migrate to real cloud infrastructure.

### Person A (Frontend)
- [ ] Build out the full UI (Home Page Ken Burns hero, Transformation Gallery).
- [ ] Build the engaging Loading State with progress steps.
- [ ] Build the full `Catalogue` page with category filters.

### Person B (Backend & Generation - YOU)
- [ ] Migrate local PostgreSQL database to AWS RDS.
- [ ] Migrate local image uploads to AWS S3 (Presigned URLs).
- [ ] Fine-tune AI generation prompts and ControlNet settings for broader room types.

### Person C (AI Detection ONLY)
- [ ] Expand catalog to ~20 products *per category*.
- [ ] Generate CLIP embeddings for all new products and sync them to the database.

---

## Phase 3: Integration & Polish (October)
**Goal:** Connect the full frontend to the real backend and polish the generation quality.

### Team Collaboration
- [ ] **Person B & C:** Combine the Generation script (B) and Detection script (C) into one continuous Colab pipeline (Generate → Detect → Embed → Search → Update DB).
- [ ] **Person A:** Connect Frontend interactive hotspots to the real vector search API results.
- [ ] **All:** Fix edge-case generation failures (e.g. image artifacts, missed hotspots).

---

## Phase 4: Launch Prep (November)
**Goal:** Deployment, testing, and stretch features.

### Person A (Frontend)
- [ ] Final UI polish and mobile responsiveness testing.
- [ ] *(Stretch Goal)* Implement Pinterest OAuth frontend UI.

### Person B (Backend & Generation - YOU)
- [ ] Deploy the FastAPI backend to an AWS EC2 instance.
- [ ] Stress test the API and database connections.
- [ ] *(Stretch Goal)* Implement Pinterest OAuth backend integration.

### Person C (AI Detection ONLY)
- [ ] Optimize the vector search thresholds (e.g. handling low-confidence matches gracefully).
