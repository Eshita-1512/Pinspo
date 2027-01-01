import shutil
import uuid
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, Request, UploadFile
from pydantic import BaseModel
from sqlmodel import Session, select

from db.database import get_session
from models.hotspot import Hotspot
from models.job import Job
from models.product import Product
from services.job_queue import UPLOAD_DIR, process_generation_job
from services.product_matching import CATALOG_CATEGORY_MAP, find_similar_products

router = APIRouter(prefix="/generate", tags=["Generation"])

_CANONICAL_CATEGORY = {
    variant: canonical
    for canonical, variants in CATALOG_CATEGORY_MAP.items()
    for variant in variants
}


class GenerateJobCreated(BaseModel):
    job_id: str


class JobStatusResponse(BaseModel):
    status: str
    generated_image_url: Optional[str] = None


class SimilarProductItem(BaseModel):
    product_id: str
    name: str
    category: str
    price: float
    image_url: str
    buy_link: str
    confidence_score: float


class HotspotItem(BaseModel):
    x_percent: float
    y_percent: float
    product_id: str
    product_name: str
    product_image_url: str
    price: float
    category: str
    buy_link: str
    confidence_score: float
    similar_products: list[SimilarProductItem] = []


class JobResultResponse(BaseModel):
    generated_image_url: str
    hotspots: list[HotspotItem]


def _resolve_url(request: Request, url: Optional[str]) -> Optional[str]:
    if not url:
        return None
    if url.startswith("http://") or url.startswith("https://"):
        return url
    base = str(request.base_url).rstrip("/")
    return f"{base}{url}"


@router.post("", response_model=GenerateJobCreated, status_code=202)
def create_generation_job(
    background_tasks: BackgroundTasks,
    room_image: UploadFile = File(...),
    style_reference_image: UploadFile = File(...),
    session: Session = Depends(get_session),
):
    """Saves uploaded images, creates an async Job record, and starts the Visual RAG worker."""
    job_id = uuid.uuid4()

    room_ext = Path(room_image.filename or "room.jpg").suffix or ".jpg"
    style_ext = Path(style_reference_image.filename or "style.jpg").suffix or ".jpg"

    room_path = UPLOAD_DIR / f"{job_id}_room{room_ext}"
    style_path = UPLOAD_DIR / f"{job_id}_style{style_ext}"

    with open(room_path, "wb") as f:
        shutil.copyfileobj(room_image.file, f)
    with open(style_path, "wb") as f:
        shutil.copyfileobj(style_reference_image.file, f)

    job = Job(
        id=job_id,
        status="processing",
        room_image_url=f"/uploads/{room_path.name}",
        style_reference_image_url=f"/uploads/{style_path.name}",
    )
    session.add(job)
    session.commit()

    background_tasks.add_task(process_generation_job, job_id, room_path, style_path)
    return GenerateJobCreated(job_id=str(job_id))


@router.get("/{job_id}/status", response_model=JobStatusResponse)
def get_job_status(
    job_id: uuid.UUID,
    request: Request,
    session: Session = Depends(get_session),
):
    """Polled by the frontend until `status` becomes 'done' or 'failed'."""
    job = session.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    return JobStatusResponse(
        status=job.status,
        generated_image_url=_resolve_url(request, job.generated_image_url),
    )


@router.get("/{job_id}/result", response_model=JobResultResponse)
def get_job_result(
    job_id: uuid.UUID,
    request: Request,
    session: Session = Depends(get_session),
):
    """Returns the generated room image URL and all shoppable hotspots (plus horizontal row alternatives)."""
    job = session.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job.status == "processing":
        raise HTTPException(status_code=409, detail="Job is still processing")
    if job.status == "failed":
        raise HTTPException(status_code=500, detail="Generation job failed")

    stmt = (
        select(Hotspot, Product)
        .join(Product, Hotspot.product_id == Product.id)
        .where(Hotspot.job_id == job_id)
    )
    rows = session.exec(stmt).all()

    hotspot_items: list[HotspotItem] = []
    for hotspot, product in rows:
        canonical_cat = _CANONICAL_CATEGORY.get(product.category, product.category)
        db_cats = CATALOG_CATEGORY_MAP.get(canonical_cat, [product.category])

        similar: list[SimilarProductItem] = []
        if product.embedding is not None:
            raw_similar = find_similar_products(
                session,
                list(product.embedding),
                limit=6,
                categories=db_cats,
            )
            similar = [SimilarProductItem(**m) for m in raw_similar]

        hotspot_items.append(
            HotspotItem(
                x_percent=hotspot.x_percent,
                y_percent=hotspot.y_percent,
                product_id=str(product.id),
                product_name=product.name,
                product_image_url=product.image_url,
                price=product.price,
                category=canonical_cat,
                buy_link=product.buy_link,
                confidence_score=hotspot.confidence_score,
                similar_products=similar,
            )
        )

    return JobResultResponse(
        generated_image_url=_resolve_url(request, job.generated_image_url) or "",
        hotspots=hotspot_items,
    )
