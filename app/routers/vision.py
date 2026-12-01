import logging

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from PIL import Image
from sqlalchemy.orm import Session

from app.database import PredictionLog, get_db
from app.models.schemas import ProductClassificationResponse
from app.pipeline import pipeline
from app.request_limits import MAX_IMAGE_BYTES
from app.security import has_operator_access
from app.services.cv_service import ImageTooLarge, ProductModelUnavailable, cv_service

logger = logging.getLogger("vision_router")
router = APIRouter(tags=["Computer Vision"])


@router.post("/recognize-face", deprecated=True, status_code=status.HTTP_410_GONE)
@router.post("/register-customer", deprecated=True, status_code=status.HTTP_410_GONE)
def disabled_biometric_endpoint():
    raise HTTPException(status_code=status.HTTP_410_GONE, detail="Customer biometrics are disabled.")


@router.post(
    "/classify-product",
    response_model=ProductClassificationResponse,
    summary="Classify a retail product image using the experimental classifier",
)
def classify_product(
    file: UploadFile = File(...),
    authorized: bool = Depends(has_operator_access),
    db: Session = Depends(get_db),
):
    if not (file.content_type or "").startswith("image/"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Provide an image file.")

    contents = file.file.read(MAX_IMAGE_BYTES + 1)
    if len(contents) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="Image exceeds 5 MiB.")

    try:
        img_bgr = cv_service.read_image_bytes(contents)
    except (ImageTooLarge, Image.DecompressionBombError) as exc:
        raise HTTPException(status_code=413, detail="Image exceeds 12 megapixels.") from exc
    except (OSError, ValueError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Image could not be decoded.") from exc

    try:
        result = cv_service.predict_product_category(img_bgr, model=pipeline.product_classifier_model)
        if authorized:
            db.add(PredictionLog(
                prediction_type="product_classification",
                category=result["category"],
                confidence=result["confidence"],
            ))
            db.commit()
        return result
    except ProductModelUnavailable as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Product classifier unavailable.") from exc
    except Exception:
        logger.exception("Product classification failed")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Product classification failed.")
