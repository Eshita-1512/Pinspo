"""
Pinspo — GPU Inference Server (Kaggle / Colab)
==============================================
Endpoints:
  GET  /health    — GPU & loaded-model status
  POST /generate  — Realistic Vision v5.1 + Spatially Masked ControlNet + Clutter Cleaning + IP-Adapter Plus + SegFormer preservation
"""

import base64
from contextlib import contextmanager
import gc
import io
import logging
from typing import Dict, List, Literal, Optional, Tuple

import cv2
import numpy as np
import torch
import torch.nn.functional as F
from diffusers import (
    ControlNetModel,
    StableDiffusionControlNetImg2ImgPipeline,
    UniPCMultistepScheduler,
)
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image
from pydantic import BaseModel, Field
from transformers import (
    SegformerForSemanticSegmentation,
    SegformerImageProcessor,
    pipeline as hf_pipeline,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("pinspo-gpu")

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
DTYPE = torch.float16 if DEVICE == "cuda" else torch.float32

BASE_SD_MODEL = "SG161222/Realistic_Vision_V5.1_noVAE"
SEGMENTER_MODEL = "nvidia/segformer-b2-finetuned-ade-512-512"

CONTROLNET_MODELS = {
    "canny": "lllyasviel/sd-controlnet-canny",
    "depth": "lllyasviel/sd-controlnet-depth",
}

PROTECTED_CLASSES = {
    "chair", "armchair", "swivel chair", "seat", "stool", "bench",
    "floor", "rug", "carpet",
}

DESK_CLASSES = {"desk", "table"}
DRAWER_CLASSES = {"chest of drawers", "cabinet"}
WALL_CLASSES = {"wall"}
CLUTTER_CLASSES = {
    "lamp", "sconce", "chandelier", "light", "light source",
    "book", "computer", "monitor", "crt screen", "screen", "television receiver",
    "painting", "poster", "bulletin board", "signboard", "mirror",
    "vase", "flower", "plant", "flora", "pot", "flowerpot",
    "clock", "box", "tray", "basket", "bag", "bottle", "can", "glass",
    "plate", "bowl", "cup", "mug", "coffee", "toy", "sculpture", "fan",
}

loaded_pipes: Dict[str, object] = {}
_depth_estimator = None


# ─── 1. Image, Clutter-Cleaning & Spatial Mask Helpers ───────────────────────
def b64_to_image(b64_string: str) -> Image.Image:
    return Image.open(io.BytesIO(base64.b64decode(b64_string))).convert("RGB")


def image_to_b64(image: Image.Image) -> str:
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("utf-8")


def canny_preprocessor(image: Image.Image, low: int = 70, high: int = 160) -> Image.Image:
    gray = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2GRAY)
    edges = cv2.Canny(gray, low, high)
    return Image.fromarray(cv2.cvtColor(edges, cv2.COLOR_GRAY2RGB))


def depth_preprocessor(image: Image.Image) -> Image.Image:
    global _depth_estimator
    if _depth_estimator is None:
        _depth_estimator = hf_pipeline(
            "depth-estimation",
            model="Intel/dpt-large",
            device=0 if DEVICE == "cuda" else -1,
        )
    return _depth_estimator(image)["depth"].convert("RGB")


PREPROCESSORS = {
    "canny": canny_preprocessor,
    "depth": depth_preprocessor,
}


def _ids_for(id2label: Dict[int, str], names: set) -> List[int]:
    ids = []
    for i, label in id2label.items():
        if any(part.strip().lower() in names for part in str(label).split(",")):
            ids.append(int(i))
    return ids


def _fill_region_with_plane(rgb_f: np.ndarray, target_mask: np.ndarray, sample_mask: np.ndarray) -> np.ndarray:
    """Fits a smooth quadratic lighting surface RGB(x, y) to clean `sample_mask` pixels and fills `target_mask`."""
    if not target_mask.any() or sample_mask.sum() < 100:
        return rgb_f
    h, w, _ = rgb_f.shape
    ys, xs = np.where(sample_mask)
    if len(ys) > 4000:
        idx = np.linspace(0, len(ys) - 1, 4000, dtype=int)
        ys_s, xs_s = ys[idx], xs[idx]
    else:
        ys_s, xs_s = ys, xs

    xn, yn = xs_s / float(w), ys_s / float(h)
    A = np.stack([np.ones_like(xn), xn, yn, xn * yn, xn * xn, yn * yn], axis=1)
    coeffs, _, _, _ = np.linalg.lstsq(A, rgb_f[ys_s, xs_s], rcond=None)

    ty, tx = np.where(target_mask)
    txn, tyn = tx / float(w), ty / float(h)
    At = np.stack([np.ones_like(txn), txn, tyn, txn * tyn, txn * txn, tyn * tyn], axis=1)
    pred = np.clip(At @ coeffs, 0, 255)
    rng = np.random.default_rng(42)
    grain = rng.normal(0.0, 1.3, size=(len(ty), 1))
    out = rgb_f.copy()
    out[ty, tx] = np.clip(pred + grain, 0, 255)
    return out


def prepare_clean_room_and_arch_mask(
    img: Image.Image,
    seg: np.ndarray,
    id2label: Dict[int, str],
) -> Tuple[Image.Image, Image.Image, Image.Image]:
    """
    1. Smoothly wipes existing removable desk/wall clutter (corkboards, old lamps, closed laptops, cups)
       using quadratic lighting-plane surface fits so the user's true wall & desk colours remain intact.
    2. Builds `arch_mask` (255 = preserve 3D desk front lip, drawers, back wall-desk seam, chair, floor, curtain;
       0 = free tabletop & wall-above-desk staging zone where ControlNet residuals are zeroed from Step 0).
    """
    w, h = img.size
    rgb = np.array(img.convert("RGB"))
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)

    desk_mask = np.isin(seg, _ids_for(id2label, DESK_CLASSES))
    drawer_mask = np.isin(seg, _ids_for(id2label, DRAWER_CLASSES))
    wall_mask = np.isin(seg, _ids_for(id2label, WALL_CLASSES))
    protect_mask = np.isin(seg, _ids_for(id2label, PROTECTED_CLASSES))
    clutter_mask = np.isin(seg, _ids_for(id2label, CLUTTER_CLASSES))

    # Per-column vertical span of the desk so diagonal perspective views keep their 3D front lip & drawers
    desk_all = desk_mask | drawer_mask
    col_top = np.full(w, int(0.45 * h), dtype=int)
    col_bottom = np.full(w, int(0.85 * h), dtype=int)
    valid_cols = np.where(desk_all.any(axis=0))[0]
    if len(valid_cols) > 10:
        for x in valid_cols:
            ys_col = np.where(desk_all[:, x])[0]
            col_top[x] = int(ys_col.min())
            col_bottom[x] = int(ys_col.max())
        col_top = np.interp(np.arange(w), valid_cols, col_top[valid_cols]).astype(int)
        col_bottom = np.interp(np.arange(w), valid_cols, col_bottom[valid_cols]).astype(int)

    yy, xx = np.mgrid[0:h, 0:w]
    col_span = np.maximum(20, col_bottom - col_top)
    col_lip_y = col_top + (0.38 * col_span).astype(int)
    above_front_lip = yy < col_lip_y[np.newaxis, :]
    above_desk_back = yy < (col_top[np.newaxis, :] + int(0.03 * h))

    # Catch unsegmented boards/posters on the wall (like wooden corkboards merged into SegFormer's 'wall' class)
    wall_clutter = np.zeros((h, w), dtype=bool)
    if wall_mask.sum() > 200:
        med_l = np.median(lab[wall_mask, 0])
        med_a = np.median(lab[wall_mask, 1])
        med_b = np.median(lab[wall_mask, 2])
        chroma_dist = np.hypot(lab[:, :, 1] - med_a, lab[:, :, 2] - med_b)
        luma_dist = np.abs(lab[:, :, 0] - med_l)

        inner_wall = cv2.erode(wall_mask.astype(np.uint8), np.ones((19, 19), np.uint8)) > 0
        color_outlier = (chroma_dist > 9.5) | ((chroma_dist > 5.5) & (luma_dist > 32.0))
        wall_anomaly = inner_wall & above_desk_back & color_outlier

        closed = cv2.morphologyEx(wall_anomaly.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((27, 27), np.uint8))
        num_lbl, lbl_map, stats, _ = cv2.connectedComponentsWithStats(closed)
        for idx in range(1, num_lbl):
            area = stats[idx, cv2.CC_STAT_AREA]
            bw, bh = stats[idx, cv2.CC_STAT_WIDTH], stats[idx, cv2.CC_STAT_HEIGHT]
            aspect = max(bw, bh) / max(1.0, min(bw, bh))
            if area > 0.003 * (h * w) and aspect < 6.0:
                wall_clutter |= (lbl_map == idx)

    full_clutter = (clutter_mask | wall_clutter) & (~protect_mask)
    dil_k = max(17, int(round(0.032 * max(h, w))) | 1)
    clutter_dil = (cv2.dilate(full_clutter.astype(np.uint8), np.ones((dil_k, dil_k), np.uint8)) > 0) & (~protect_mask)

    clean_f = rgb.astype(np.float32)
    if clutter_dil.sum() > 50:
        wall_target = clutter_dil & above_desk_back
        desk_target = clutter_dil & (~above_desk_back)

        clean_wall_samples = wall_mask & (~clutter_dil) & above_desk_back
        clean_desk_samples = desk_mask & (~clutter_dil) & (~drawer_mask) & above_front_lip
        if clean_desk_samples.sum() < 150:
            clean_desk_samples = desk_mask & (~clutter_dil)

        filled_f = _fill_region_with_plane(clean_f, wall_target, clean_wall_samples)
        filled_f = _fill_region_with_plane(filled_f, desk_target, clean_desk_samples)

        blur_k = max(31, int(round(0.05 * max(h, w))) | 1)
        alpha = cv2.GaussianBlur(clutter_dil.astype(np.float32), (blur_k, blur_k), 0)[..., None]
        clean_f = clean_f * (1.0 - alpha) + filled_f * alpha

    clean_rgb = np.clip(clean_f, 0, 255).astype(np.uint8)

    erode_k = max(13, int(round(0.02 * max(h, w))) | 1)
    tabletop_interior = cv2.erode(
        ((desk_mask | clutter_dil) & above_front_lip & (~drawer_mask)).astype(np.uint8),
        np.ones((erode_k, erode_k), np.uint8),
    ) > 0

    desk_x_min = max(0, int(valid_cols.min()) - int(0.03 * w)) if len(valid_cols) > 10 else 0
    desk_x_max = min(w, int(valid_cols.max()) + int(0.03 * w)) if len(valid_cols) > 10 else w
    in_desk_x = (xx >= desk_x_min) & (xx <= desk_x_max)

    wall_interior = cv2.erode(
        ((wall_mask | wall_clutter) & above_desk_back).astype(np.uint8),
        np.ones((erode_k, erode_k), np.uint8),
    ) > 0
    wall_staging = wall_interior & in_desk_x & (yy > int(0.04 * h))
    back_seam_band = np.abs(yy - col_top[np.newaxis, :]) <= max(8, int(0.014 * h))

    staging_zone = (tabletop_interior | wall_staging | clutter_dil) & (~protect_mask) & (~drawer_mask)
    staging_zone &= above_front_lip | above_desk_back
    staging_zone[back_seam_band & (~clutter_mask)] = False

    arch_mask_u8 = (~staging_zone).astype(np.uint8) * 255

    edges = cv2.Canny(cv2.cvtColor(clean_rgb, cv2.COLOR_RGB2GRAY), 70, 160)
    edges[staging_zone] = 0
    arch_canny = cv2.cvtColor(edges, cv2.COLOR_GRAY2RGB)

    return Image.fromarray(clean_rgb), Image.fromarray(arch_canny), Image.fromarray(arch_mask_u8)


@contextmanager
def masked_controlnet(controlnet: torch.nn.Module, arch_mask_pil: Optional[Image.Image]):
    """
    Scales ControlNet's multi-scale residual feature maps by `arch_mask` (1 on desk structure/drawers/room,
    0 inside the tabletop & wall staging zone). Unlike black Canny pixels—which force flat edgeless areas—
    zeroing the residuals lets UNet generate crisp 3D objects from Step 0 while keeping room geometry locked.
    """
    if arch_mask_pil is None:
        yield
        return

    mask_np = np.array(arch_mask_pil.convert("L"), dtype=np.float32) / 255.0
    mask_np = cv2.GaussianBlur(mask_np, (21, 21), 0)
    mask_cpu = torch.from_numpy(mask_np)[None, None, :, :]

    def _hook(_module, _inputs, out):
        is_tuple = isinstance(out, tuple)
        down_samples = out[0] if is_tuple else out.down_block_res_samples
        mid_sample = out[1] if is_tuple else out.mid_block_res_sample

        scaled_downs = tuple(
            s * F.interpolate(mask_cpu.to(device=s.device, dtype=s.dtype), size=s.shape[-2:], mode="area")
            for s in down_samples
        )
        scaled_mid = mid_sample * F.interpolate(
            mask_cpu.to(device=mid_sample.device, dtype=mid_sample.dtype),
            size=mid_sample.shape[-2:],
            mode="area",
        )
        if is_tuple:
            return scaled_downs, scaled_mid
        out.down_block_res_samples = scaled_downs
        out.mid_block_res_sample = scaled_mid
        return out

    handle = controlnet.register_forward_hook(_hook)
    try:
        yield
    finally:
        handle.remove()


def composite_preserved(generated: Image.Image, original: Image.Image, mask_u8: np.ndarray) -> Image.Image:
    """Blends `original` back onto `generated` wherever `mask_u8 == 255` with a soft 3px feather."""
    sigma = max(2.0, 0.004 * max(original.size))
    alpha = cv2.GaussianBlur(mask_u8.astype(np.float32) / 255.0, (0, 0), sigma)
    alpha[alpha < 0.01] = 0.0
    alpha = np.clip(alpha, 0.0, 1.0)[..., None]

    gen_arr = np.asarray(generated.convert("RGB").resize(original.size, Image.LANCZOS), np.float32)
    orig_arr = np.asarray(original.convert("RGB"), np.float32)
    out = gen_arr * (1.0 - alpha) + orig_arr * alpha
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


# ─── 2. Model Loaders & VRAM Management ──────────────────────────────────────
def free_memory():
    """Unloads heavy models while keeping lightweight SegFormer cached."""
    to_remove = [k for k in list(loaded_pipes.keys()) if k != "segformer"]
    if to_remove:
        logger.info(f"🧹 Unloading pipelines from VRAM: {to_remove}")
        for k in to_remove:
            del loaded_pipes[k]
        gc.collect()
        if DEVICE == "cuda":
            torch.cuda.empty_cache()


def load_segmenter():
    if "segformer" not in loaded_pipes:
        logger.info("⏳ Loading SegFormer room segmenter...")
        proc = SegformerImageProcessor.from_pretrained(SEGMENTER_MODEL)
        model = SegformerForSemanticSegmentation.from_pretrained(SEGMENTER_MODEL).to(DEVICE).eval()
        loaded_pipes["segformer"] = (proc, model)
    return loaded_pipes["segformer"]


def segment_room(image: Image.Image):
    proc, model = load_segmenter()
    inputs = proc(images=image, return_tensors="pt").to(DEVICE)
    with torch.no_grad():
        logits = model(**inputs).logits
    logits = torch.nn.functional.interpolate(
        logits, size=(image.height, image.width), mode="bilinear", align_corners=False
    )
    seg = logits.argmax(1)[0].cpu().numpy()
    id2label = {int(k): v for k, v in model.config.id2label.items()}
    return seg, id2label


def load_sd_pipeline(preprocessor_type: str = "canny"):
    key = f"sd15-{preprocessor_type}"
    if key in loaded_pipes:
        return loaded_pipes[key]

    free_memory()
    logger.info(f"⏳ Loading Realistic Vision + ControlNet [{preprocessor_type}]...")
    controlnet = ControlNetModel.from_pretrained(CONTROLNET_MODELS[preprocessor_type], torch_dtype=DTYPE)
    pipe = StableDiffusionControlNetImg2ImgPipeline.from_pretrained(
        BASE_SD_MODEL,
        controlnet=controlnet,
        torch_dtype=DTYPE,
        safety_checker=None,
    )

    for weight in ("ip-adapter-plus_sd15.bin", "ip-adapter_sd15.bin"):
        try:
            pipe.load_ip_adapter("h94/IP-Adapter", subfolder="models", weight_name=weight)
            logger.info(f"✅ Loaded IP-Adapter ({weight})")
            break
        except Exception as e:
            logger.warning(f"⚠️ Could not load {weight}: {e}")

    pipe.scheduler = UniPCMultistepScheduler.from_config(pipe.scheduler.config)
    if DEVICE == "cuda":
        try:
            pipe.enable_xformers_memory_efficient_attention()
        except Exception:
            pass
        pipe.enable_model_cpu_offload()

    loaded_pipes[key] = pipe
    return pipe


# ─── 3. Request / Response Schemas ───────────────────────────────────────────
class GenerateRequest(BaseModel):
    image_b64: str
    prompt: str
    style_image_b64: Optional[str] = None
    negative_prompt: str = (
        "ugly, blurry, out of focus, motion blur, distorted, low quality, bad anatomy, deformed, "
        "floating objects, transparent, ghosted, double exposure, faded objects, "
        "multiple plants, garden, greenhouse, row of flowerpots, overgrown foliage, "
        "grainy, watermark, signature, cartoon, 3d render, messy clutter"
    )
    preprocessor: Literal["canny", "depth"] = "canny"
    strength: float = Field(default=0.76, ge=0.1, le=1.0)
    ip_adapter_scale: float = Field(default=0.28, ge=0.0, le=1.0)
    num_inference_steps: int = Field(default=45, ge=10, le=60)
    guidance_scale: float = Field(default=7.5, ge=1.0, le=20.0)
    controlnet_conditioning_scale: float = Field(default=0.88, ge=0.0, le=2.0)
    control_guidance_start: float = Field(default=0.0, ge=0.0, le=1.0)
    control_guidance_end: float = Field(default=0.80, ge=0.1, le=1.0)
    clean_tabletop: bool = True
    preserve_floor_and_chair: bool = True
    seed: Optional[int] = None
    output_width: int = Field(default=576, ge=256, le=1280)
    output_height: int = Field(default=1024, ge=256, le=1280)


class GenerateResponse(BaseModel):
    image_b64: str
    preprocessed_b64: str
    seed_used: int


# ─── 4. FastAPI App & Endpoints ──────────────────────────────────────────────
app = FastAPI(title="Pinspo GPU Server", version="2.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "version": "2.1.0",
        "device": DEVICE,
        "gpu": torch.cuda.get_device_name(0) if DEVICE == "cuda" else "cpu",
        "loaded_pipelines": list(loaded_pipes.keys()),
    }


@app.post("/generate", response_model=GenerateResponse)
def generate_image(req: GenerateRequest):
    try:
        orig_img = b64_to_image(req.image_b64).resize((req.output_width, req.output_height), Image.LANCZOS)

        seg_data = None
        if req.clean_tabletop or req.preserve_floor_and_chair:
            seg_data = segment_room(orig_img)

        arch_mask_pil: Optional[Image.Image] = None
        if req.clean_tabletop and req.preprocessor == "canny" and seg_data is not None:
            seg, id2label = seg_data
            base_img, control_image, arch_mask_pil = prepare_clean_room_and_arch_mask(orig_img, seg, id2label)
        else:
            base_img = orig_img
            control_image = PREPROCESSORS[req.preprocessor](orig_img)

        pipe = load_sd_pipeline(req.preprocessor)
        ip_loaded = getattr(pipe.unet, "encoder_hid_proj", None) is not None

        style_image = None
        if req.style_image_b64 and ip_loaded:
            style_image = b64_to_image(req.style_image_b64)
            pipe.set_ip_adapter_scale(req.ip_adapter_scale)
        elif ip_loaded:
            pipe.set_ip_adapter_scale(0.0)

        seed = req.seed if req.seed is not None else int(torch.randint(0, 2**32, (1,)).item())
        gen = torch.Generator(device=DEVICE).manual_seed(seed)

        kwargs = {
            "prompt": req.prompt,
            "image": base_img,
            "control_image": control_image,
            "negative_prompt": req.negative_prompt,
            "num_inference_steps": req.num_inference_steps,
            "guidance_scale": req.guidance_scale,
            "controlnet_conditioning_scale": req.controlnet_conditioning_scale,
            "control_guidance_start": req.control_guidance_start,
            "control_guidance_end": req.control_guidance_end,
            "strength": req.strength,
            "generator": gen,
        }
        if ip_loaded:
            kwargs["ip_adapter_image"] = style_image if style_image is not None else base_img

        with masked_controlnet(pipe.controlnet, arch_mask_pil):
            result = pipe(**kwargs).images[0]

        if req.preserve_floor_and_chair and seg_data is not None:
            seg, id2label = seg_data
            protect_ids = _ids_for(id2label, PROTECTED_CLASSES)
            protect_mask = (np.isin(seg, protect_ids).astype(np.uint8)) * 255
            if protect_mask.sum() > 0:
                result = composite_preserved(result, orig_img, protect_mask)

        return GenerateResponse(
            image_b64=image_to_b64(result),
            preprocessed_b64=image_to_b64(control_image),
            seed_used=seed,
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Generation failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
