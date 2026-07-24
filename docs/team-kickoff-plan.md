# Pinspo Team Kickoff & Plan

## Team Roles
- **Frontend Developer:** Owns UI (pages, components, animations, hotspot rendering, upload flow).
- **Backend & Generation Developer (Person B / You):** Owns the *entire* backend (FastAPI, Postgres, Job Queue) and the first half of the AI pipeline (Stable Diffusion / ControlNet).
- **Detection Developer (Person C):** Owns *only* the second half of the AI pipeline (Grounding DINO object detection, CLIP embeddings, querying vector search).

## Build Order / Milestones
1. **Validate AI Generation Quality (Local/Colab):** Confirm ControlNet + IP-Adapter output is viable before building infrastructure.
2. **Parallel Shells:** 
   - Backend builds upload/job endpoints & manual product catalog.
   - Frontend builds UI using the mocked API contract.
3. **Wire AI Pipeline:** Connect frontend to the real API (hotspots remain manually placed).
4. **Automate Hotspot Detection:** Integrate Grounding DINO, CLIP, and pgvector (Expect this to take the most time).
5. **Pinterest OAuth:** Add real Pinterest login/integration (Lowest priority).

## Known Constraints & Friction Points
- **Hosting/Compute:** AWS free tier lacks GPUs. Phase 1 AI compute must run on Google Colab/Kaggle.
- **Product Catalog:** Amazon PA-API is gated. Must use manual SiteStripe curation (~20 products/category).
- **Match Quality:** Bounded by the diversity of the curated catalog.
- **Detection Prompting:** Grounding DINO requires careful tuning of text prompts for accurate bounding boxes.
- **Time/Availability:** Team is juggling college/internships. Milestone 4 cannot be rushed.

## Key Decisions & Resolutions
- **Colab-Backend Connection:** We will use a **Database Polling** approach. Colab will directly query the AWS RDS Postgres database for pending jobs, process them, and write the results back. This avoids the fragility of ngrok and network tunneling.
- **Low-Confidence Matches:** For Phase 1, we will show the closest available match regardless of the confidence score. We will refine match thresholds in later phases once the core flow is stable.
- **Grounding DINO Prompts:** We will start with a static list of categories (e.g., "chair. sofa. table. lamp. rug. plant."). Once the base flow is solid, we will evolve this to be dynamically generated based on the uploaded picture.
