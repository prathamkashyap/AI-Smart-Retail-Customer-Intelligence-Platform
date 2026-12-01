import os
import logging
from typing import Tuple, List, Dict, Any, Optional
import numpy as np
import cv2
from PIL import Image
import io

from app.config import settings

logger = logging.getLogger("cv_service")
logging.basicConfig(level=logging.INFO)


class ProductModelUnavailable(RuntimeError):
    pass


class ImageTooLarge(ValueError):
    pass


class ComputerVisionService:

    def __init__(self):
        # Load Haar Cascade for face detection if supported by OpenCV build
        cascade_path = os.path.join(settings.DATA_DIR, "haarcascade_frontalface_default.xml")
        if not os.path.exists(cascade_path) and hasattr(cv2, "data"):
            cascade_path = os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml")

        self.face_cascade = None
        if hasattr(cv2, "CascadeClassifier") and os.path.exists(cascade_path):
            try:
                self.face_cascade = cv2.CascadeClassifier(cascade_path)
                logger.info(f"Loaded Haar Cascade face detector from {cascade_path}")
            except Exception as e:
                logger.warning(f"Could not initialize CascadeClassifier: {e}")

        # Categories for product classification
        self.product_categories = ["Shoes", "Clothes", "Electronics", "Groceries", "Bags"]

    # ------------------------------------------------------------------
    # A1. OPENCV IMAGE PREPROCESSING & FACE DETECTION
    # ------------------------------------------------------------------
    def read_image_bytes(self, image_bytes: bytes) -> np.ndarray:
        """Converts uploaded raw image bytes into an OpenCV BGR numpy array."""
        with Image.open(io.BytesIO(image_bytes)) as image:
            if image.width * image.height > 12_000_000:
                raise ImageTooLarge("Image exceeds 12 megapixels.")
            img_np = np.array(image.convert("RGB"))
        # Convert RGB to BGR for OpenCV
        return cv2.cvtColor(img_np, cv2.COLOR_RGB2BGR)

    def preprocess_image(
        self, img_bgr: np.ndarray, target_size: Tuple[int, int] = (224, 224)
    ) -> Dict[str, Any]:
        """
        Applies OpenCV image processing pipeline:
        - Grayscale conversion
        - Resize to target_size
        - Gaussian Blur (5x5)
        - Canny Edge Detection
        """
        h, w, c = img_bgr.shape
        resized = cv2.resize(img_bgr, target_size, interpolation=cv2.INTER_AREA)
        gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        edges = cv2.Canny(blurred, 100, 200)

        edge_pixel_count = int(np.count_nonzero(edges))

        return {
            "original_shape": (h, w, c),
            "resized_shape": (target_size[1], target_size[0], 3),
            "gray": gray,
            "blurred": blurred,
            "edges": edges,
            "edge_pixel_count": edge_pixel_count,
            "resized_bgr": resized,
        }

    def detect_faces_haar(self, img_bgr: np.ndarray) -> List[Tuple[int, int, int, int]]:
        """Return only detections reported by the Haar cascade."""
        if self.face_cascade is None or self.face_cascade.empty():
            return []

        gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
        faces = self.face_cascade.detectMultiScale(
            gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30)
        )
        return [(int(x), int(y), int(w), int(h)) for x, y, w, h in faces]

    # ------------------------------------------------------------------
    # A2. PRODUCT CLASSIFICATION
    # ------------------------------------------------------------------
    def extract_image_features(self, img_bgr: np.ndarray) -> np.ndarray:
        """
        Extracts robust visual feature vector using HSV color histogram & spatial grids.
        """
        resized = cv2.resize(img_bgr, (64, 64))
        hsv = cv2.cvtColor(resized, cv2.COLOR_BGR2HSV)
        
        # Color histogram features across 3 channels
        hist_h = cv2.calcHist([hsv], [0], None, [16], [0, 180])
        hist_s = cv2.calcHist([hsv], [1], None, [16], [0, 256])
        hist_v = cv2.calcHist([hsv], [2], None, [16], [0, 256])
        
        hist_feat = np.concatenate([hist_h, hist_s, hist_v]).flatten()
        hist_feat = hist_feat / (np.linalg.norm(hist_feat) + 1e-7)

        spatial_feat = cv2.resize(cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY), (16, 16)).flatten()
        spatial_feat = spatial_feat / (np.linalg.norm(spatial_feat) + 1e-7)

        return np.concatenate([hist_feat, spatial_feat])

    def predict_product_category(
        self, img_bgr: np.ndarray, model: Optional[Any] = None
    ) -> Dict[str, Any]:
        """
        Predicts product category (Shoes, Clothes, Electronics, Groceries, Bags)
        and confidence score.
        """
        if model is None:
            raise ProductModelUnavailable("Product model is missing.")

        prep = self.preprocess_image(img_bgr)
        features = self.extract_image_features(img_bgr).reshape(1, -1)
        try:
            probabilities = model.predict_proba(features)[0]
            classes = model.classes_
            prob_dict = {str(category): float(probability) for category, probability in zip(classes, probabilities)}
            category = str(classes[int(np.argmax(probabilities))])
        except Exception as exc:
            logger.exception("Product model inference failed")
            raise ProductModelUnavailable("Product model inference failed.") from exc

        return {
            "category": category,
            "confidence": prob_dict[category],
            "all_probabilities": prob_dict,
            "preprocessing": {
                "original_size": list(prep["original_shape"]),
                "resized_size": list(prep["resized_shape"]),
                "has_blur": True,
                "edge_pixels": prep["edge_pixel_count"],
            },
        }


cv_service = ComputerVisionService()
