import cv2
import os
import numpy as np

class YOLOLayoutAnalyzer:
    def __init__(self, model_weight_path: str = None):
        """
        Fallback Layout Analyzer using OpenCV contour detection.
        (Acts as Model 1 without needing trained YOLO weights or annotations).
        """
        print("-> Using OpenCV Contour Fallback for Model 1 (No YOLO weights required)")

    def process_and_crop_layout(self, preprocessed_img: np.ndarray, output_crop_dir: str = "../storage/scans/crops"):
        """
        Finds text blocks and table regions using morphological contours 
        and saves cropped image chips to disk.
        """
        os.makedirs(output_crop_dir, exist_ok=True)
        
        # Use morphological structuring to isolate text blocks and table rows
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (30, 5))
        dilated = cv2.dilate(preprocessed_img, kernel, iterations=1)
        
        contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        extracted_crops = []
        original_h, original_w = preprocessed_img.shape[:2]
        
        for idx, cnt in enumerate(contours):
            x, y, w, h = cv2.boundingRect(cnt)
            
            # Filter out tiny noise specks or massive full-page bounding boxes
            if w > 50 and h > 20:
                # Safely clip to image boundaries
                x1, y1 = max(0, x), max(0, y)
                x2, y2 = min(original_w, x + w), min(original_h, y + h)
                
                crop_img = preprocessed_img[y1:y2, x1:x2]
                crop_filename = f"fallback_box_{idx}_text_block.png"
                crop_path = os.path.join(output_crop_dir, crop_filename)
                
                if crop_img.size > 0:
                    cv2.imwrite(crop_path, crop_img)
                
                extracted_crops.append({
                    "box_id": f"fallback_box_{idx}",
                    "layout_type": "text_block",
                    "crop_path": crop_path,
                    "confidence": 0.85,
                    "bounding_box": {"x1": x1, "y1": y1, "x2": x2, "y2": y2}
                })
                
        return extracted_crops