import cv2
import numpy as np
import os

def preprocess_image(image_path: str) -> np.ndarray:
    """
    Loads a raw scanned land record image, removes background noise, 
    and applies adaptive binarization.
    """
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image path not found: {image_path}")

    # 1. Load image in grayscale
    img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise ValueError(f"Failed to decode image from {image_path}")

    # 2. Non-local means denoising to clear background stains
    denoised = cv2.fastNlMeansDenoising(img, h=30)

    # 3. Adaptive Thresholding (Binarization) to pop text out
    binary_img = cv2.adaptiveThreshold(
        denoised, 255, 
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
        cv2.THRESH_BINARY, 11, 2
    )
    
    return binary_img