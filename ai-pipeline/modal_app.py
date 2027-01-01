"""
Pinspo — Serverless 20B Multimodal Room Editor on Modal
=======================================================
Model : `ovedrive/Qwen-Image-Edit-2511-4bit` (20B Qwen-Image-Edit-2511 selective NF4)
GPU   : NVIDIA L40S (48 GB VRAM) — scales to 0 after 60s idle ($0.00 when idle)
Safety: Weights baked into container Image ($0 Volume storage fees), max_containers=1.

Deploy:
    .\\backend\\venv\\Scripts\\modal.exe deploy ai-pipeline/modal_app.py
"""

import base64
import io
import logging
import time
from typing import Optional

import modal

MODEL_REPO = "ovedrive/Qwen-Image-Edit-2511-4bit"
WEIGHTS_DIR = "/weights/qwen-edit-2511"


def download_model_to_image():
    """Runs on a free CPU builder during `modal deploy` — zero GPU credits used, $0 image storage."""
    from huggingface_hub import snapshot_download

    print(f"Downloading {MODEL_REPO} into container image ({WEIGHTS_DIR})...")
    snapshot_download(
        repo_id=MODEL_REPO,
        local_dir=WEIGHTS_DIR,
    )
    print("Model weights cached in image successfully!")


image = (
    modal.Image.debian_slim(python_version="3.11")
    .pip_install(
        "torch>=2.6.0",
        "torchvision",
        "diffusers>=0.37.0",
        "transformers>=4.51.0",
        "accelerate>=1.2.0",
        "bitsandbytes>=0.45.0",
        "safetensors>=0.4.5",
        "sentencepiece",
        "huggingface_hub[hf_transfer]",
        "fastapi[standard]",
        "pillow",
    )
    .env({"HF_HUB_ENABLE_HF_TRANSFER": "1"})
    .run_function(download_model_to_image, timeout=1800)
)

app = modal.App("pinspo-qwen-room-editor")


@app.cls(
    image=image,
    gpu="L40S",
    scaledown_window=60,   # Immediately shuts down GPU 60s after request ($0 when idle)
    max_containers=1,      # Hard cap: never spin up more than 1 GPU container
    timeout=240,           # Hard 4-minute cap per request
)
class PinspoQwenEditor:
    @modal.enter()
    def load_pipeline(self):
        import torch
        from diffusers import QwenImageEditPlusPipeline

        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger("pinspo-modal")
        t0 = time.time()
        self.logger.info("Loading Qwen-Image-Edit-2511 (20B NF4) pipeline...")

        self.pipe = QwenImageEditPlusPipeline.from_pretrained(
            WEIGHTS_DIR,
            torch_dtype=torch.bfloat16,
        )
        self.pipe.enable_model_cpu_offload()
        self.logger.info(f"Pipeline ready in {time.time() - t0:.1f}s!")

    @modal.asgi_app()
    def web(self):
        import torch
        from fastapi import FastAPI, HTTPException
        from fastapi.middleware.cors import CORSMiddleware
        from PIL import Image
        from pydantic import BaseModel, Field

        web_app = FastAPI(title="Pinspo Qwen-Image-Edit-2511 Server", version="3.0.0")
        web_app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_methods=["*"],
            allow_headers=["*"],
        )

        class GenerateRequest(BaseModel):
            image_b64: str
            prompt: str
            style_image_b64: Optional[str] = None
            negative_prompt: str = (
                "blurry, distorted, low quality, deformed furniture, floating objects, "
                "extra chairs, cluttered mess, text watermark, cartoon, 3d render"
            )
            num_inference_steps: int = Field(default=24, ge=8, le=40)
            guidance_scale: float = Field(default=4.0, ge=1.0, le=10.0)
            seed: Optional[int] = None
            output_width: int = Field(default=704, ge=256, le=1280)
            output_height: int = Field(default=896, ge=256, le=1280)

        class GenerateResponse(BaseModel):
            image_b64: str
            preprocessed_b64: str
            seed_used: int

        def b64_to_pil(b64_str: str) -> Image.Image:
            return Image.open(io.BytesIO(base64.b64decode(b64_str))).convert("RGB")

        def pil_to_b64(img: Image.Image) -> str:
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            return base64.b64encode(buf.getvalue()).decode("utf-8")

        @web_app.get("/health")
        def health():
            gpu_name = torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu"
            return {
                "status": "ok",
                "engine": "Qwen-Image-Edit-2511 (20B)",
                "gpu": gpu_name,
            }

        @web_app.post("/generate", response_model=GenerateResponse)
        def generate(req: GenerateRequest):
            try:
                t0 = time.time()
                # Qwen-Image-Edit uses 32px spatial patches (16x VAE * 2x patch_size)
                out_w = max(256, int(round(req.output_width / 32)) * 32)
                out_h = max(256, int(round(req.output_height / 32)) * 32)

                room_img = b64_to_pil(req.image_b64).resize((out_w, out_h), Image.LANCZOS)
                input_images = [room_img]
                if req.style_image_b64:
                    style_img = b64_to_pil(req.style_image_b64)
                    style_img.thumbnail((1024, 1024), Image.LANCZOS)
                    input_images.append(style_img)

                seed = (
                    req.seed
                    if req.seed is not None
                    else int(torch.randint(0, 2**31 - 1, (1,)).item())
                )
                generator = torch.Generator(device="cpu").manual_seed(seed)

                with torch.inference_mode():
                    result = self.pipe(
                        image=input_images,
                        prompt=req.prompt,
                        negative_prompt=req.negative_prompt or " ",
                        num_inference_steps=req.num_inference_steps,
                        true_cfg_scale=req.guidance_scale,
                        width=out_w,
                        height=out_h,
                        generator=generator,
                    ).images[0]

                self.logger.info(
                    f"Generated {out_w}x{out_h} room in {time.time() - t0:.1f}s (seed={seed})"
                )
                out_b64 = pil_to_b64(result)
                return GenerateResponse(
                    image_b64=out_b64,
                    preprocessed_b64=pil_to_b64(room_img),
                    seed_used=seed,
                )
            except Exception as e:
                self.logger.error(f"Generation failed: {e}", exc_info=True)
                raise HTTPException(status_code=500, detail=str(e))

        return web_app
