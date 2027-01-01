# Pinspo — The Complete Engineering Master Guide
## Architecture, Codebase Walkthrough, ML Mechanics & Design Decisions

This document is your definitive technical manual for **Pinspo**. It explains how every single system works, breaks down existing code section by section, clarifies the underlying AI mathematics (diffusion, ControlNet, IP-Adapter, CLIP, vector search), details why previous tests produced poor outputs, and outlines every design choice and trade-off available to you.

---

## 1. High-Level Architecture & End-to-End Dataflow

Pinspo connects **Computer Vision**, **Generative Diffusion**, and **Vector Similarity Search** into a seamless shopping and visual styling experience.

```mermaid
flowchart TD
    subgraph Client ["Frontend (React + Tailwind)"]
        U["User Uploads:<br/>1. Room/Desk Photo<br/>2. Style Inspiration Photo"]
        P["Poll Status: /generate/{job_id}/status"]
        R["Render Result:<br/>Styled Image + Clickable Hotspots"]
        S["Horizontal Product Shelf<br/>(One Active Row, Amazon Buy Link)"]
    end

    subgraph Backend ["FastAPI Backend (Local/EC2)"]
        API["POST /generate<br/>Creates Job in Postgres<br/>Returns job_id"]
        JQ["Async Worker / Background Task"]
        PM["Product Matching Service<br/>(pgvector Cosine Distance)"]
        DB[(PostgreSQL + pgvector<br/>Products, Jobs, Hotspots)]
    end

    subgraph AI ["AI Compute Engine (Google Colab GPU / Modal)"]
        PRE["Preprocessors<br/>(MiDaS Depth / Canny / Lineart)"]
        GEN["Stable Diffusion + ControlNet<br/>+ IP-Adapter (Style Transfer)"]
        DET["Object Detector<br/>(OwlViT / Grounding DINO)<br/>Extracts Bounding Boxes"]
        CLIP["CLIP Vision Encoder<br/>Generates 512-dim Embeddings"]
    end

    U -->|POST room + style| API
    API -->|Save record| DB
    API -->|Dispatch job| JQ
    JQ -->|Send base64 images| PRE
    PRE --> GEN
    GEN -->|Generated Image| DET
    DET -->|Cropped Objects| CLIP
    CLIP -->|Embeddings + BBoxes| PM
    PM -->|Nearest Neighbor Query| DB
    PM -->|Write Hotspots & Status='done'| DB
    Client -->|Polling| P
    P -->|Status check| DB
    P -->|When 'done'| R
    R -->|Click Hotspot| S
```

---

## 2. Core Machine Learning Concepts Explained

Before reading the code, here are the foundational machine learning concepts that power Pinspo.

### A. Latent Diffusion Models (Stable Diffusion 1.5)
* **What it is:** Unlike older generative models (GANs) that generate pixels directly in RGB space, Stable Diffusion works in a **compressed latent space** (compressed $8\times$ by a Variational Autoencoder, or VAE). A $512\times512\times3$ image becomes a compact $64\times64\times4$ latent tensor.
* **The Process:** Pure Gaussian noise is iteratively "denoised" over a series of steps (e.g., 20–30 steps) directed by text embeddings (via a CLIP text encoder) and conditioning signals.
* **Why SD 1.5?** It has the largest ecosystem of community-fine-tuned checkpoints (photorealism, interior design), lowest VRAM consumption (~4–6 GB), and the fastest inference time on free Google Colab T4 GPUs.

### B. ControlNet — Geometry & Layout Preservation
* **The Problem:** Plain Stable Diffusion ignores room layouts; if you ask for a "modern bedroom," it invents a completely new room from scratch, changing window positions, desk shapes, and camera angles.
* **The Solution:** ControlNet clones the weights of the SD UNet model and trains a dedicated branch using an edge/geometry map:
  * **Canny Edge:** Extracts pixel-level gradient boundaries. It constrains the outlines of furniture while leaving flat surfaces unconstrained.
  * **MiDaS Depth:** Estimates relative distance from the camera (grayscale depth gradient). Light = close, Dark = far. It locks 3D spatial volumes in place.
  * **MLSD (Mobile Line Segment Detection):** Detects straight architectural lines (corners, windows, ceiling lines) while ignoring organic textures.
* **Key Hyperparameters:**
  * `controlnet_conditioning_scale` ($0.0 \to 2.0$): How strictly the output must match the control map. At $1.5+$, the model cannot deviate even slightly from the input. At $0.7 - 0.9$, the layout is preserved while allowing new decorative objects to emerge.
  * `control_guidance_end` ($0.0 \to 1.0$): When to turn off ControlNet during the denoising steps. Setting this to `0.75` means ControlNet enforces the desk structure for the first 75% of denoising, and for the remaining 25%, the model is free to synthesize creative decorative items on top!

### C. IP-Adapter (Image Prompt Adapter)
* **The Problem:** Text prompts cannot capture exact aesthetic nuances (e.g., specific lighting warmth, matte desk pad textures, pastel blue color tones).
* **The Solution:** IP-Adapter takes a reference image, passes it through a frozen CLIP image encoder, projects the image features into tokens, and injects them directly into SD's UNet via **decoupled cross-attention layers**.
* **Result:** It injects the "vibe", lighting, colors, and textures of the Pinterest reference without needing any fine-tuning.

### D. Img2Img & Denoising Strength
* In text-to-image, generation begins with 100% random Gaussian noise.
* In **Img2Img**, the original photo is encoded into latents, and partial noise is added:
  $$\text{noisy\_latents} = \sqrt{\alpha} \cdot \text{original\_latents} + \sqrt{1 - \alpha} \cdot \text{noise}$$
* The parameter `strength` ($0.0 \to 1.0$) controls how much noise is added:
  * `strength = 0.2`: Almost identical to the original image; barely any change.
  * `strength = 0.6`: 40% original, 60% new. Colors and minor textures shift, but large objects remain identical.
  * `strength = 0.85`: 15% original, 85% new. Drastic creative re-styling while retaining the structural outline when combined with ControlNet.

### E. Object Detection (OwlViT vs Grounding DINO)
* Traditional detectors (like standard YOLOv8) can only detect 80 fixed COCO classes (e.g., person, dog, car). They cannot detect "desk organizer", "pen holder", or "monitor riser".
* **Open-Vocabulary / Zero-Shot Detectors** take **text queries** alongside the image:
  * You pass: `["desk lamp", "indoor plant", "desk pad", "pegboard", "laptop"]`.
  * The model aligns image patches with text embeddings and outputs exact bounding box coordinates $[x_{\min}, y_{\min}, x_{\max}, y_{\max}]$ and confidence scores.
  * **OwlViT (`google/owlvit-base-patch32`):** Lightweight, runs fast on CPU or small GPUs, natively supported in Hugging Face `transformers`.
  * **Grounding DINO:** Higher accuracy, heavier model, ideal for production.

### F. CLIP Embeddings & pgvector Matching
* **CLIP (Contrastive Language-Image Pre-training):** Maps images and text into the exact same 512-dimensional vector space.
* If you pass a cropped photo of an architect desk lamp through CLIP's vision encoder, it outputs a vector $\vec{v}_1 \in \mathbb{R}^{512}$.
* If you pass product catalog images from Amazon through CLIP, each product has a pre-computed vector $\vec{v}_p \in \mathbb{R}^{512}$.
* **Cosine Similarity in pgvector:**
  $$\text{Cosine Similarity} = \frac{\vec{v}_1 \cdot \vec{v}_p}{\|\vec{v}_1\| \|\vec{v}_p\|}$$
* In PostgreSQL using `pgvector`, the operator `<=>` computes Cosine Distance ($1 - \text{Similarity}$):
  ```sql
  SELECT id, name, price, buy_link, (embedding <=> query_vec) AS distance
  FROM product
  ORDER BY distance ASC
  LIMIT 1;
  ```
  The product with the smallest distance is mathematically the closest visual match in your store!

---

## 3. Deep Dive into the Codebase (Section by Section)

Let's inspect every file currently written in the project and understand what every line does.

---

### File 1: `ai-pipeline/colab/pinspo_colab_server.py`

This is the FastAPI server running on Google Colab GPU that handles image generation.

#### Lines 50–99: Preprocessors
```python
def canny_preprocessor(image: Image.Image, low_threshold: int = 100, high_threshold: int = 200) -> Image.Image:
    image_np = np.array(image)
    gray = cv2.cvtColor(image_np, cv2.COLOR_RGB2GRAY)
    edges = cv2.Canny(gray, low_threshold, high_threshold)
    edges_rgb = cv2.cvtColor(edges, cv2.COLOR_GRAY2RGB)
    return Image.fromarray(edges_rgb)
```
* **What it does:** Converts the PIL image into a grayscale NumPy array, runs OpenCV's Canny edge detector between gradient thresholds (100 and 200), and converts back to 3-channel RGB because the neural network expects 3 channels.
* **Why it matters:** Canny generates thin white outlines on a black background. It preserves the perimeter of the desk without locking the empty surface.

```python
def depth_preprocessor(image: Image.Image) -> Image.Image:
    global _depth_estimator
    if _depth_estimator is None:
        _depth_estimator = hf_pipeline(
            "depth-estimation",
            model="Intel/dpt-large",
            device=0 if torch.cuda.is_available() else -1,
        )
    depth_out = _depth_estimator(image)["depth"]
    return depth_out.convert("RGB")
```
* **What it does:** Uses Intel's DPT-Large vision transformer to predict a 3D depth map. It caches the model in `_depth_estimator` so it doesn't reload into memory on every request.

#### Lines 108–132: Zero-Shot Delta Object Detection
```python
DEFAULT_DESK_VOCAB = [
    "laptop", "monitor", "keyboard", "mouse", "plant", 
    "lamp", "poster", "mug", "headphones", "chair", 
    "notebook", "pen", "books", "microphone", "speaker",
    "clock", "picture frame", "figurine"
]
```
* **Vocabulary:** The candidate list of items to look for.
```python
def calculate_missing_objects(main_image, reference_image, threshold=0.1):
    detector = load_detector()
    main_res = detector(main_image, candidate_labels=DEFAULT_DESK_VOCAB)
    ref_res = detector(reference_image, candidate_labels=DEFAULT_DESK_VOCAB)
    
    main_objs = {r["label"] for r in main_res if r["score"] >= threshold}
    ref_objs = {r["label"] for r in ref_res if r["score"] >= threshold}
    
    missing = ref_objs - main_objs
    return list(missing)
```
* **Set Theory Math:** Finds all items present in the reference style desk ($\text{ref\_objs}$) that are absent from the user's bare desk ($\text{main\_objs}$):
  $$\text{missing} = \text{ref\_objs} \setminus \text{main\_objs}$$
* Example: If reference has `{'lamp', 'plant', 'laptop'}` and user has `{'chair'}`, missing is `['lamp', 'plant', 'laptop']`.

#### Lines 140–208: Pipeline Loading & VRAM Management
```python
def free_memory():
    global loaded_pipes
    keys_to_delete = [k for k in loaded_pipes.keys() if k != "owlvit"]
    if keys_to_delete:
        for k in keys_to_delete:
            del loaded_pipes[k]
        gc.collect()
        if DEVICE == "cuda":
            torch.cuda.empty_cache()
```
* **Critical VRAM Management:** Google Colab free tier gives ~15 GB GPU RAM and ~12 GB System RAM. Holding multiple diffusion pipelines (SD 1.5, ControlNet, IP-Adapter, InstructPix2Pix) simultaneously causes Colab to crash with an **Out Of Memory (OOM)** error. This function deletes unused models and forces Python's garbage collector (`gc.collect()`) and PyTorch's CUDA cache (`torch.cuda.empty_cache()`) to release memory.

```python
pipe = StableDiffusionControlNetImg2ImgPipeline.from_pretrained(
    "runwayml/stable-diffusion-v1-5",
    controlnet=controlnet,
    torch_dtype=DTYPE,
    safety_checker=None,
)
pipe.load_ip_adapter("h94/IP-Adapter", subfolder="models", weight_name="ip-adapter_sd15.bin")
pipe.enable_model_cpu_offload()
```
* **`torch_dtype=torch.float16`:** Uses 16-bit floating point numbers instead of 32-bit, cutting VRAM usage in half without perceptible quality loss.
* **`safety_checker=None`:** Disables the NSFW black-image filter, saving ~1.2 GB of GPU RAM.
* **`pipe.enable_model_cpu_offload()`:** Keeps sub-modules (Text Encoder, UNet, VAE) on CPU and only moves the currently calculating module to GPU VRAM during inference.

#### Lines 309–383: The Main Generation Endpoint (`POST /generate`)
```python
# 1. Resize input to output dimensions
input_image = input_image.resize((request.output_width, request.output_height), Image.LANCZOS)

# 2. Extract control map
control_image = preprocessor_fn(input_image)

# 3. Inject style if style image is given
if request.style_image_b64:
    style_image = b64_to_image(request.style_image_b64)
    pipe.set_ip_adapter_scale(request.ip_adapter_scale)

# 4. Run diffusion
result_image = pipe(
    prompt=request.prompt,
    image=input_image,           # Starting latent for Img2Img
    control_image=control_image, # ControlNet conditioning
    negative_prompt=request.negative_prompt,
    num_inference_steps=request.num_inference_steps,
    guidance_scale=request.guidance_scale,
    controlnet_conditioning_scale=request.controlnet_conditioning_scale,
    strength=request.strength,
    generator=generator,
).images[0]
```
* **Step-by-step logic:**
  1. Scales input image using high-quality Lanczos resampling.
  2. Runs edge or depth estimation.
  3. Sets IP-Adapter scale ($0.5$).
  4. Runs the multi-modal pipeline combining:
     * Starting photo (`image`)
     * Structural guide (`control_image`)
     * Style photo (`ip_adapter_image`)
     * Guidance text (`prompt`)
     * Exclusions (`negative_prompt`)

---

### File 2: `backend/models/*.py`

These files define the PostgreSQL relational schema using **SQLModel** (which merges Pydantic validation with SQLAlchemy ORM).

#### `backend/models/product.py`
```python
class Product(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    name: str
    category: str
    image_url: str
    price: float
    buy_link: str
    style_tags: Optional[str] = None
    embedding: Optional[list[float]] = Field(default=None, sa_column=Column(Vector(512)))
```
* **`Vector(512)`:** Uses the `pgvector` extension to store 512-dimensional floating-point vectors from CLIP.
* Stores essential e-commerce attributes (name, category, price, affiliate link).

#### `backend/models/job.py`
```python
class Job(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    status: str = Field(default="processing")
    room_image_url: Optional[str] = None
    style_reference_image_url: Optional[str] = None
    generated_image_url: Optional[str] = None
```
* Tracks long-running async generation jobs. Status moves from `processing` $\to$ `done` (or `failed`).

#### `backend/models/hotspot.py`
```python
class Hotspot(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    job_id: uuid.UUID = Field(foreign_key="job.id")
    product_id: uuid.UUID = Field(foreign_key="product.id")
    x_percent: float
    y_percent: float
    confidence_score: float
```
* **`x_percent`, `y_percent`:** Percentage coordinates ($0.0 \to 100.0$) relative to the image dimensions.
* **Why percentages?** Because the frontend displays images responsively on mobile and desktop screens. Absolute pixel values ($x=240\text{px}$) break when the image scales, but percentages (`top: 42%; left: 65%`) always point to the exact same physical spot on the table!

---

## 4. Root Cause Analysis: Why Your Previous Tests Produced Bad Results

Let's dissect the exact mechanical failure of both tests:

### Analysis of Test 1: `test_generated_depth.png` (Empty, Flat, Blue-Tinted Desk)
```
Input: Empty Desk Image
Parameters sent in test_colab.py:
  negative_prompt = "...new furniture, extra objects, additional items, changed layout, extra plants, extra pots, extra chairs, extra lamps..."
  controlnet_conditioning_scale = 1.5 (using Depth)
  prompt = "A beautifully decorated room, high quality, photorealistic, 4k"
  ip_adapter_scale = 0.5
```
* **Fatal Error 1 (The Self-Sabotaging Negative Prompt):** The negative prompt explicitly told Stable Diffusion: *“Do NOT add new furniture, do NOT add extra objects, do NOT add plants, do NOT add lamps.”* When the diffusion model tried to form a desk lamp or plant, the negative prompt penalized those tokens, forcing the model to erase them and keep the table bare.
* **Fatal Error 2 (Depth Over-Conditioning at 1.5):** The depth map of the desk is a completely flat surface. At `scale = 1.5`, the model was strictly forbidden from placing any 3D geometry protruding above that flat plane.
* **Fatal Error 3 (Vague Prompt):** `"A beautifully decorated room"` gave the model zero specific directives. IP-Adapter noticed the blue posters and notes in your reference photo, so it turned the desk surface blue to satisfy the color prompt.

### Analysis of Test 2: `test_generated_addition.png` (Melted, Split, Warped Desk)
```
Input: Empty Desk Image
Endpoint: /generate-addition (InstructPix2Pix)
Prompt: "add a laptop, lamp, plants to the desk"
```
* **Fatal Error (InstructPix2Pix lacks structural awareness):** InstructPix2Pix was designed for simple global edits (e.g., *"make it snow"*, *"turn day into night"*). It has **no ControlNet, no depth maps, and no coordinate geometry**.
* When instructed to add multiple physical objects to a 3D perspective scene, it attempts to redraw the entire image from scratch, causing perspective collapse: the chair turned into a mutant stool, the desk split in half, and the legs turned into warped wooden sticks.

---

## 5. Architectural Choices, Alternatives & Trade-offs

Here are the key technical decisions you face, along with the pros, cons, and recommendations for each:

### Decision 1: Base Checkpoint for Diffusion
| Model | Pros | Cons | Verdict |
|---|---|---|---|
| **Base SD 1.5 (`runwayml/stable-diffusion-v1-5`)** | Original baseline, low VRAM. | Muddy 2022 aesthetics, plastic textures, poor lighting. | ❌ **Do not use.** |
| **Realistic Vision v5.1 / epiCRealism** | Drop-in replacement for SD 1.5, uses identical ControlNet/IP-Adapter, gorgeous photorealism, crisp wood grain and lighting. | Still 512×512 native resolution. | ✅ **Best choice for Phase 1 Colab.** |
| **SDXL (Stable Diffusion XL)** | Native 1024×1024 resolution, superior prompt adherence. | Needs 12–16 GB VRAM; slower inference; high risk of Colab T4 OOM. | 🟡 Great for Phase 2 on dedicated GPUs. |

### Decision 2: Structural Control Mechanism
| Method | How it works | Best for |
|---|---|---|
| **ControlNet Depth (`Intel/dpt-large`)** | Controls 3D distance field. | Best for whole-room layouts where walls and furniture should stay fixed, but struggles if you need new objects placed on empty surfaces unless scale is $\le 0.8$. |
| **ControlNet Canny / Lineart** | Controls outlines and edges only. | **Best for desk styling!** It holds the desk edge and chair shape fixed, but leaves the empty space above the desk and walls completely free to draw lamps, plants, and pegboards. |
| **Inpainting with ControlNet** | User/system masks only the tabletop surface and wall; only the masked region is regenerated. | Highest precision. Guarantees the original desk and chair remain 100% pixel-untouched while only redecorating surfaces. |

### Decision 3: Style Reference Injection
| Method | Description | Quality & Performance |
|---|---|---|
| **Standard IP-Adapter (`ip-adapter_sd15.bin`)** | Projects single global image embedding. | Great for global color mood; misses fine object details. |
| **IP-Adapter Plus (`ip-adapter-plus_sd15.bin`)** | Uses ViT-H vision encoder with 16 tokens of cross-attention. | ✅ **Recommended.** Captures actual shapes, lamp styles, and decor motifs from the reference image. |

### Decision 4: Object Detection for Hotspots
| Tool | Mechanism | Latency | Accuracy |
|---|---|---|---|
| **OwlViT (`google/owlvit-base-patch32`)** | Zero-shot vision transformer via HF pipeline. | Fast (~0.3s) | Moderate (good for common items). |
| **Grounding DINO Tiny** | State-of-the-art open-vocabulary detector. | Moderate (~0.8s) | High (superb bounding box localization). |
| **YOLO-World** | Real-time open-vocabulary detector. | Ultra-fast (~0.05s) | High; slightly harder to setup in Colab. |

### Decision 5: Async Backend Architecture
* **Why Asynchronous?** An image generation pipeline takes 15–35 seconds. HTTP requests on web clients timeout or drop after 30 seconds.
* **Pattern:**
  1. Frontend submits upload $\to$ Backend writes `Job(status="processing")` to database $\to$ returns `{ "job_id": "uuid" }` immediately ($< 100\text{ms}$).
  2. Worker processes job in background and updates DB when finished.
  3. Frontend polls `GET /generate/{job_id}/status` every 2 seconds. When status is `"done"`, it fetches the result and renders hotspots.
* **Technology:** FastAPI `BackgroundTasks` is perfect for development; Celery + Redis or Arq is ideal for production scaling.

---

## 6. Actionable Blueprint: How to Achieve Beautiful Results

To immediately turn the current blurry outputs into photorealistic Pinterest-styled rooms:

### Step 1: Update Server Parameters in `pinspo_colab_server.py`
1. **Swap the base model:**
   ```python
   # Replace "runwayml/stable-diffusion-v1-5" with:
   base_model = "SG161222/Realistic_Vision_V5.1_noVAE"
   ```
2. **Upgrade IP-Adapter:**
   ```python
   pipe.load_ip_adapter("h94/IP-Adapter", subfolder="models", weight_name="ip-adapter-plus_sd15.bin")
   ```
3. **Clean the Negative Prompt:**
   ```python
   negative_prompt = (
       "ugly, deformed, disfigured, poor quality, bad anatomy, "
       "grainy, watermark, signature, cartoon, 3d render, oversaturated"
   )
   ```
4. **Use Canny Edge with Guided Control End:**
   ```python
   # Preprocessor: "canny"
   # controlnet_conditioning_scale: 0.85
   # control_guidance_end: 0.75
   # strength: 0.8
   ```

### Step 2: Seed the Catalog with Real Embeddings
* Read [Product_catalogue - Sheet1.csv](file:///c:/Users/ESHITA/Pinspo/Product_catalogue%20-%20Sheet1.csv) (82 products).
* Download each image, run through CLIP (`openai/clip-vit-base-patch32`), and insert the 512-dim embedding into Postgres.

### Step 3: Wire Backend & Frontend
* Connect the FastAPI `/generate` route to the Colab server.
* Mount React frontend upload UI and interactive hotspot viewer.

---

> [!TIP]
> Keep this document open as your technical compass. Whenever you modify a pipeline parameter, check the mathematical implications detailed in Section 2 to predict its exact effect on the output.

