from typing import Tuple, Dict, Any
import numpy as np
import cv2
from PIL import Image
import io

class ImageTooLarge(ValueError):
    pass


class ComputerVisionService:

    # Biometric helpers and the legacy synthetic classifier are intentionally
    # absent. This service only decodes bounded public product images.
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

cv_service = ComputerVisionService()
