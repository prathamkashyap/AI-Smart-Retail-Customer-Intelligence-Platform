from __future__ import annotations

import logging

import anyio
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from PIL import Image

from app.inference import inference_executor
from app.models.schemas import ProductClassificationResponse
from app.persistence import record_product
from app.pipeline import pipeline
from app.request_limits import MAX_IMAGE_BYTES
from app.security import enforce_public_inference_rate_limit, has_operator_access
from app.services.cv_service import ImageTooLarge, ProductModelUnavailable, cv_service

logger = logging.getLogger("vision_router")
router = APIRouter(tags=["Computer Vision"])


@router.post("/recognize-face", deprecated=True, status_code=status.HTTP_410_GONE)
@router.post("/register-customer", deprecated=True, status_code=status.HTTP_410_GONE)
def disabled_biometric_endpoint() -> None:
    raise HTTPException(status_code=status.HTTP_410_GONE, detail="Customer biometrics are disabled.")


@router.post(
    "/classify-product",
    response_model=ProductClassificationResponse,
    summary="Classify a retail product image using the experimental classifier",
)
async def classify_product(
    file: UploadFile = File(...),
    authorized: bool = Depends(has_operator_access),
    _rate_limit: None = Depends(enforce_public_inference_rate_limit),
) -> ProductClassificationResponse:
    if not (file.content_type or "").startswith("image/"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Provide an image file.")
    contents = await file.read(MAX_IMAGE_BYTES + 1)
    await file.close()
    if len(contents) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="Image exceeds 5 MiB.")
    try:
        image = await inference_executor.run(cv_service.read_image_bytes, contents)
        result = await inference_executor.run(cv_service.predict_product_category, image, pipeline.product_classifier_model)
        if authorized:
            await anyio.to_thread.run_sync(record_product, result["category"], result["confidence"])
        return ProductClassificationResponse.model_validate(result)
    except (ImageTooLarge, Image.DecompressionBombError) as exc:
        raise HTTPException(status_code=413, detail="Image exceeds 12 megapixels.") from exc
    except (OSError, ValueError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Image could not be decoded.") from exc
    except ProductModelUnavailable as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Product classifier unavailable.") from exc
    except HTTPException:
        raise
    except Exception:
        logger.exception("Product classification failed")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Product classification failed.")
