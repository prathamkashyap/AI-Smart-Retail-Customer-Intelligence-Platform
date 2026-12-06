from __future__ import annotations

import logging

import anyio
import cv2
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from PIL import Image

from app.errors import ApiError
from app.inference import inference_executor
from app.models.schemas import ProductClassificationResponse, VisualSearchResponse
from app.persistence import record_product
from app.request_limits import MAX_IMAGE_BYTES
from app.security import enforce_public_inference_rate_limit, has_operator_access
from app.services.cv_service import ImageTooLarge, cv_service
from app.services.product_vision_service import ProductVisionUnavailable, product_vision_service

logger = logging.getLogger("vision_router")
router = APIRouter(tags=["Computer Vision"])


async def _decoded_rgb(file: UploadFile):
    """Bound and decode content; filename and MIME metadata are not trusted."""
    contents = await file.read(MAX_IMAGE_BYTES + 1)
    await file.close()
    if len(contents) > MAX_IMAGE_BYTES:
        raise ApiError(413, "image_too_large", "Image exceeds 5 MiB.")
    try:
        bgr = await inference_executor.run(cv_service.read_image_bytes, contents)
        return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    except (ImageTooLarge, Image.DecompressionBombError) as exc:
        raise ApiError(413, "image_dimensions_too_large", "Image exceeds 12 megapixels.") from exc
    except (OSError, ValueError) as exc:
        raise ApiError(400, "invalid_image", "Image could not be decoded.") from exc


@router.post("/recognize-face", deprecated=True, status_code=status.HTTP_410_GONE)
@router.post("/register-customer", deprecated=True, status_code=status.HTTP_410_GONE)
def disabled_biometric_endpoint() -> None:
    raise HTTPException(status_code=status.HTTP_410_GONE, detail="Customer biometrics are disabled.")


@router.post(
    "/classify-product",
    response_model=ProductClassificationResponse,
    summary="Classify a product image with the configured genuine vision model",
)
async def classify_product(
    file: UploadFile = File(...),
    authorized: bool = Depends(has_operator_access),
    _rate_limit: None = Depends(enforce_public_inference_rate_limit),
) -> ProductClassificationResponse:
    try:
        image = await _decoded_rgb(file)
        result = await inference_executor.run(product_vision_service.classify, image)
        if authorized:
            await anyio.to_thread.run_sync(record_product, result["category"], result["confidence"])
        return ProductClassificationResponse.model_validate(result)
    except ProductVisionUnavailable as exc:
        raise ApiError(status.HTTP_503_SERVICE_UNAVAILABLE, "vision_model_unavailable", "Genuine product classification is unavailable.") from exc
    except HTTPException:
        raise
    except Exception:
        logger.exception("Product classification failed")
        raise ApiError(status.HTTP_500_INTERNAL_SERVER_ERROR, "vision_inference_failed", "Product classification failed.")


@router.post(
    "/visual-search",
    response_model=VisualSearchResponse,
    summary="Find similar catalog products with genuine normalized image embeddings",
)
async def visual_search(
    file: UploadFile = File(...),
    limit: int = 5,
    _rate_limit: None = Depends(enforce_public_inference_rate_limit),
) -> VisualSearchResponse:
    if not 1 <= limit <= 20:
        raise ApiError(422, "invalid_search_limit", "limit must be between 1 and 20.")
    try:
        image = await _decoded_rgb(file)
        return VisualSearchResponse.model_validate(await inference_executor.run(product_vision_service.search, image, limit=limit))
    except ProductVisionUnavailable as exc:
        raise ApiError(status.HTTP_503_SERVICE_UNAVAILABLE, "vision_model_unavailable", "Genuine visual search is unavailable.") from exc
    except HTTPException:
        raise
    except Exception:
        logger.exception("Visual product search failed")
        raise ApiError(status.HTTP_500_INTERNAL_SERVER_ERROR, "vision_search_failed", "Visual product search failed.")
