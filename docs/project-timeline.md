# Pinspo Project Timeline (July – Nov 2026)

**Schedule Context:** The team works exclusively on **Saturdays and Sundays**.
**Key Milestone:** A working prototype focused specifically on a **"Study Table"** room generation + hotspots by **End of August (August 29-30)**.

## Team Breakdown
- **Person A:** Frontend Developer
- **Person B (You):** The Entire Backend (FastAPI, DB, APIs) & AI Generation Pipeline (ControlNet + IP-Adapter)
- **Person C:** AI Detection Pipeline ONLY (Grounding DINO + CLIP embeddings)

---

## Phase 1: The "Study Table" Prototype (Now – End of August)
*Goal: Get an end-to-end MVP working specifically for study desks/tables. Cut all non-essential UI features.*
*(Weekends: Jul 25-26, Aug 1-2, Aug 8-9, Aug 15-16, Aug 22-23, Aug 29-30)*

- **Person A (Frontend):** 
  - Build the barebones `Visualize` page (upload two images).
  - Build the barebones `Result` page to show the image + hardcoded or simple hotspot dots.
  - Skip the complex Home Page animations for now.
- **Person B (You):** 
  - Initialize FastAPI backend, create **PostgreSQL** database (with `pgvector`), local image storage, and `POST /generate` API endpoints.
  - Build the Colab script to poll the DB, run ControlNet + IP-Adapter on a study desk image, and upload the generated image back.
- **Person C (AI Detection ONLY):** 
  - Create a manual CSV catalog of ~10-20 study desk items (lamp, monitor stand, pen holder).
  - Generate **CLIP embeddings** for these items and insert them into the `pgvector` database.
  - Setup Grounding DINO to detect objects and use vector search to match them to the DB.

**🏆 MILESTONE (Aug 29-30):** Upload a picture of a messy study table + a Pinterest aesthetic image → get a styled study table back with 2-3 clickable hotspots driven by real vector search.

---

## Phase 2: Expanding Categories & Data Wiring (September)
*Goal: Expand from just study tables to full rooms (bedrooms, living rooms), and migrate to real cloud infrastructure.*
*(Weekends: Sep 5-6, Sep 12-13, Sep 19-20, Sep 26-27)*

- **Person A (Frontend):** 
  - Build out the full UI (Home Page Ken Burns hero, Transformation Gallery, engaging Loading State).
  - Build the full `Catalogue` page with category filters.
- **Person B (You):** 
  - Migrate local PostgreSQL to AWS RDS.
  - Migrate local image uploads → AWS S3 (Presigned URLs).
  - Fine-tune AI generation prompts and ControlNet settings for broader room types.
- **Person C (AI Detection ONLY):** 
  - Expand catalog to 20 products *per category*.
  - Generate CLIP embeddings for all new products.

---

## Phase 3: Integration & Polish (October)
*Goal: Connect the full frontend to the real backend and polish the generation quality.*
*(Weekends: Oct 3-4, Oct 10-11, Oct 17-18, Oct 24-25, Oct 31)*

- **Team Collaboration:** 
  - Combine the Generation script (Person B) and Detection script (Person C) into one continuous Colab pipeline (Generate → Detect → Embed → Search → Update DB).
  - Connect Frontend interactive hotspots to the real vector search results.
  - Fix edge-case generation failures (e.g. image artifacts, missed hotspots).

---

## Phase 4: Launch Prep (November)
*Goal: Deployment, testing, and stretch features.*
*(Weekends: Nov 1-2, Nov 7-8, Nov 14-15, Nov 21-22, Nov 28-29)*

- **Person B (You):** 
  - Deploy the FastAPI backend to an AWS EC2 instance.
  - Stress testing the API and database connections.
  - *(Stretch Goal)* Implement Pinterest OAuth backend integration.
- **Person C (AI Detection ONLY):** 
  - Optimize the vector search thresholds (handling low-confidence matches gracefully).
