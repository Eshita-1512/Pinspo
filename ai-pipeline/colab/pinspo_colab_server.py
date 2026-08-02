# =============================================================================
# PINSPO - Google Colab AI Generation Server
# =============================================================================
# Run each cell in order inside Google Colab (GPU Runtime T4 or better).
# This notebook starts a FastAPI server and exposes it publicly via ngrok,
# so the Pinspo backend can call it to generate interior design images.
# =============================================================================


# ─── CELL 1: Install dependencies ────────────────────────────────────────────
# Run this first. It will take ~2-3 minutes.
# !pip install -q diffusers transformers accelerate xformers controlnet-aux
# !pip install -q fastapi uvicorn pyngrok nest-asyncio opencv-python-headless


# ─── CELL 2: Verify GPU ───────────────────────────────────────────────────────
# import torch
# print(f"✅ CUDA Available: {torch.cuda.is_available()}")
# print(f"   GPU: {torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'None — switch to GPU runtime!'}")


# ─── CELL 3: Core imports ────────────────────────────────────────────────────
import io
import base64
import asyncio
import logging
import numpy as np
import cv2
import torch

from PIL import Image
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, Literal

from diffusers import (
    StableDiffusionControlNetImg2ImgPipeline,
    ControlNetModel,
    UniPCMultistepScheduler,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("pinspo-colab")

# ─── CELL 4: Preprocessors ───────────────────────────────────────────────────
# (Same logic as ai-pipeline/generation/preprocessors.py, inlined here so
#  the Colab notebook is fully self-contained.)

def canny_preprocessor(image: Image.Image, low_threshold: int = 100, high_threshold: int = 200) -> Image.Image:
    """Extract structural edges using Canny — captures outlines of all objects."""
    image_np = np.array(image)
    gray = cv2.cvtColor(image_np, cv2.COLOR_RGB2GRAY)
    edges = cv2.Canny(gray, low_threshold, high_threshold)
    edges_rgb = cv2.cvtColor(edges, cv2.COLOR_GRAY2RGB)
    return Image.fromarray(edges_rgb)

def mlsd_preprocessor(image: Image.Image) -> Image.Image:
    """Extract straight architectural lines using MLSD — ideal for walls and windows."""
    from controlnet_aux import MLSDdetector
    processor = MLSDdetector.from_pretrained("lllyasviel/ControlNet")
    return processor(image)

def depth_preprocessor(image: Image.Image) -> Image.Image:
    """
    Extract a depth map using MiDaS (via transformers).
    This is the BEST preprocessor for preserving furniture position and room structure
    because it encodes 3D spatial information — where each object is in Z-space.
    The model uses relative depth so no absolute scale is needed.
    """
    from transformers import pipeline as hf_pipeline
    import torch

    # Use Intel's MiDaS model via HuggingFace — downloaded once and cached
    depth_estimator = hf_pipeline(
        "depth-estimation",
        model="Intel/dpt-large",
        device=0 if torch.cuda.is_available() else -1,
    )
    depth_output = depth_estimator(image)["depth"]  # returns a PIL grayscale image

    # Convert grayscale depth to RGB (ControlNet expects 3-channel input)
    depth_rgb = depth_output.convert("RGB")
    return depth_rgb

PREPROCESSORS = {
    "canny": canny_preprocessor,
    "mlsd":  mlsd_preprocessor,
    "depth": depth_preprocessor,
}

CONTROLNET_MODELS = {
    "canny": "lllyasviel/sd-controlnet-canny",
    "mlsd":  "lllyasviel/sd-controlnet-mlsd",
    "depth": "lllyasviel/sd-controlnet-depth",
}

# ─── CELL 5: Pipeline loader (loads once at startup) ─────────────────────────

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
DTYPE  = torch.float16 if DEVICE == "cuda" else torch.float32

loaded_pipes = {}  # cache: { "canny": pipe, "mlsd": pipe }

def load_pipeline(preprocessor_type: str = "canny"):
    """Load (or retrieve from cache) a ControlNet pipeline for the given preprocessor."""
    if preprocessor_type in loaded_pipes:
        logger.info(f"♻️  Using cached pipeline for: {preprocessor_type}")
        return loaded_pipes[preprocessor_type]

    logger.info(f"⏳ Loading ControlNet model for: {preprocessor_type} ...")

    controlnet = ControlNetModel.from_pretrained(
        CONTROLNET_MODELS[preprocessor_type], torch_dtype=DTYPE
    )
    pipe = StableDiffusionControlNetImg2ImgPipeline.from_pretrained(
        "runwayml/stable-diffusion-v1-5",
        controlnet=controlnet,
        torch_dtype=DTYPE,
        safety_checker=None,   # disable to save VRAM on Colab T4
    )
    
    # Load IP-Adapter for style reference injection
    try:
        logger.info("⏳ Loading IP-Adapter...")
        pipe.load_ip_adapter("h94/IP-Adapter", subfolder="models", weight_name="ip-adapter_sd15.bin")
    except Exception as e:
        logger.warning(f"⚠️ Could not load IP-Adapter (maybe missing network?): {e}")

    pipe.scheduler = UniPCMultistepScheduler.from_config(pipe.scheduler.config)

    if DEVICE == "cuda":
        try:
            pipe.enable_xformers_memory_efficient_attention()
        except Exception:
            pass
        # Enable model cpu offload to save VRAM, since we now have IP-Adapter, Base Model, and ControlNet
        pipe.enable_model_cpu_offload()

    loaded_pipes[preprocessor_type] = pipe
    logger.info(f"✅ Pipeline for '{preprocessor_type}' ready!")
    return pipe

# ─── CELL 6: Request / Response schemas ──────────────────────────────────────

class GenerateRequest(BaseModel):
    image_b64: str                          # Base64-encoded room image (PNG/JPEG)
    prompt: str                             # e.g. "A modern Scandinavian bedroom..."
    style_image_b64: Optional[str] = None   # Base64-encoded reference decoration image
    negative_prompt: str = (
        "ugly, blurry, distorted, bad anatomy, low quality, watermark, text, "
        "new furniture, extra objects, additional items, changed layout, "
        "moved walls, extra plants, extra pots, extra chairs, extra lamps"
    )
    # 'depth' is the recommended default — it preserves 3D structure/furniture positions.
    # Use 'canny' for edge-only structure, 'mlsd' for architecture (walls/windows only).
    preprocessor: Literal["canny", "mlsd", "depth"] = "depth"
    
    # Img2Img specific params
    strength: float = Field(default=0.6, ge=0.1, le=1.0) # 0.6 means 40% original, 60% new
    ip_adapter_scale: float = Field(default=0.5, ge=0.0, le=1.0) # How much the style image affects the result
    
    num_inference_steps: int = Field(default=30, ge=10, le=60)
    guidance_scale: float = Field(default=7.5, ge=1.0, le=20.0)
    # 1.5 = strong structure adherence. Lower = more creative but changes layout.
    # Go up to 2.0 if furniture is still moving.
    controlnet_conditioning_scale: float = Field(default=1.5, ge=0.0, le=2.0)
    seed: Optional[int] = None
    output_width: int = Field(default=512, ge=256, le=768)
    output_height: int = Field(default=512, ge=256, le=768)

class GenerateResponse(BaseModel):
    image_b64: str      # Base64-encoded generated image (PNG)
    preprocessed_b64: str  # Base64-encoded edge/control image (for debugging in frontend)
    seed_used: int

# ─── CELL 7: FastAPI app ─────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Pre-load the depth pipeline on startup — it's the best for structure preservation."""
    logger.info("🚀 Starting Pinspo Colab server, pre-loading Depth pipeline...")
    load_pipeline("depth")
    yield
    logger.info("🛑 Server shutting down.")

app = FastAPI(
    title="Pinspo AI Generation Server",
    description="ControlNet-powered interior design image generation running on Google Colab GPU.",
    version="1.0.0",
    lifespan=lifespan,
)

# Allow all origins so the Pinspo backend (any IP) can reach this.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── CELL 8: Helper utilities ─────────────────────────────────────────────────

def b64_to_image(b64_string: str) -> Image.Image:
    """Decode a base64 string to a PIL Image."""
    image_bytes = base64.b64decode(b64_string)
    return Image.open(io.BytesIO(image_bytes)).convert("RGB")

def image_to_b64(image: Image.Image) -> str:
    """Encode a PIL Image to a base64 PNG string."""
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode("utf-8")

# ─── CELL 9: API Endpoints ───────────────────────────────────────────────────

@app.get("/health")
def health_check():
    """Quick health-check — the Pinspo backend pings this before sending work."""
    return {
        "status": "ok",
        "device": DEVICE,
        "gpu": torch.cuda.get_device_name(0) if DEVICE == "cuda" else "cpu",
        "loaded_pipelines": list(loaded_pipes.keys()),
    }


@app.post("/generate", response_model=GenerateResponse)
def generate_image(request: GenerateRequest):
    """
    Main generation endpoint.

    Flow:
      1. Decode base64 input image
      2. Resize to requested output dimensions
      3. Run preprocessor (Canny / MLSD) to get control image
      4. Run ControlNet Stable Diffusion pipeline
      5. Return both the generated image and the control image as base64
    """
    try:
        # 1. Decode input image
        input_image = b64_to_image(request.image_b64)

        # 2. Resize to target size
        input_image = input_image.resize(
            (request.output_width, request.output_height), Image.LANCZOS
        )

        # 3. Run preprocessor
        preprocessor_fn = PREPROCESSORS.get(request.preprocessor)
        if preprocessor_fn is None:
            raise HTTPException(status_code=400, detail=f"Unknown preprocessor: {request.preprocessor}")

        control_image = preprocessor_fn(input_image)
        logger.info(f"📐 Preprocessed image with '{request.preprocessor}'")

        # 4. Load / retrieve pipeline
        pipe = load_pipeline(request.preprocessor)
        
        # 4b. Decode style image and set IP-Adapter scale if provided
        style_image = None
        if request.style_image_b64:
            style_image = b64_to_image(request.style_image_b64)
            pipe.set_ip_adapter_scale(request.ip_adapter_scale)
            logger.info(f"🖼️ Injecting Style via IP-Adapter (Scale: {request.ip_adapter_scale})")
        else:
            pipe.set_ip_adapter_scale(0.0)

        # 5. Set up generator for reproducibility
        actual_seed = request.seed if request.seed is not None else torch.randint(0, 2**32, (1,)).item()
        generator = torch.Generator(device=DEVICE).manual_seed(actual_seed)

        # 6. Run inference (Img2Img + ControlNet + IP-Adapter)
        logger.info(f"🎨 Generating with seed={actual_seed}, steps={request.num_inference_steps}, strength={request.strength}...")
        
        # Build kwargs for the pipeline
        pipeline_kwargs = {
            "prompt": request.prompt,
            "image": input_image,               # Original image as the starting latent (Img2Img)
            "control_image": control_image,     # Edge/Depth map for ControlNet
            "negative_prompt": request.negative_prompt,
            "num_inference_steps": request.num_inference_steps,
            "guidance_scale": request.guidance_scale,
            "controlnet_conditioning_scale": request.controlnet_conditioning_scale,
            "strength": request.strength,       # Denoising strength (preserves original colors)
            "generator": generator,
        }
        
        if style_image:
            pipeline_kwargs["ip_adapter_image"] = style_image
            
        result_image = pipe(**pipeline_kwargs).images[0]

        logger.info("✅ Generation complete!")

        # 7. Return results
        return GenerateResponse(
            image_b64=image_to_b64(result_image),
            preprocessed_b64=image_to_b64(control_image),
            seed_used=actual_seed,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Generation failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/preprocess")
def preprocess_only(image_b64: str, preprocessor: str = "canny"):
    """
    Utility endpoint: just run the preprocessor without full generation.
    Useful for the frontend to preview the edge map before generating.
    """
    try:
        input_image = b64_to_image(image_b64)
        preprocessor_fn = PREPROCESSORS.get(preprocessor)
        if preprocessor_fn is None:
            raise HTTPException(status_code=400, detail=f"Unknown preprocessor: {preprocessor}")
        control_image = preprocessor_fn(input_image)
        return {"preprocessed_b64": image_to_b64(control_image)}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ─── CELL 10: Start server with ngrok tunnel ──────────────────────────────────
# Run this LAST cell to launch the server and get your public URL.
#
# SETUP: Paste your ngrok auth token from https://dashboard.ngrok.com/
#
# import nest_asyncio
# import uvicorn
# from pyngrok import ngrok, conf
#
# NGROK_AUTH_TOKEN = "PASTE_YOUR_NGROK_TOKEN_HERE"   # ← replace this
#
# conf.get_default().auth_token = NGROK_AUTH_TOKEN
# ngrok.kill()  # kill any existing tunnels
#
# # Open a public HTTP tunnel on port 8000
# public_url = ngrok.connect(8000)
# print("=" * 60)
# print(f"  🌐 PUBLIC URL: {public_url}")
# print(f"  🔗 Health check: {public_url}/health")
# print(f"  📬 Generate:     {public_url}/generate")
# print("=" * 60)
# print("  → Copy the PUBLIC URL above into your .env as COLAB_API_URL")
# print("=" * 60)
#
# nest_asyncio.apply()
# uvicorn.run(app, host="0.0.0.0", port=8000)
