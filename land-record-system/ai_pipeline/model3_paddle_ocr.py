import os

# CRITICAL: Restrict CPU thread allocation BEFORE importing paddle to prevent macOS memory spikes
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["VECLIB_MAXIMUM_THREADS"] = "1"
os.environ["NUMEXPR_NUM_THREADS"] = "1"

from paddleocr import PaddleOCR

class OCRTextExtractor:
    def __init__(self):
        """
        Model 3: PaddleOCR Engine with CPU thread limits and lightweight flags 
        configured to run safely on macOS without memory crashes.
        """
        print("-> Loading lightweight PaddleOCR engines with thread limits...")
        self.ocr_engine = PaddleOCR(
            lang='en',
            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
            use_textline_orientation=False,
            enable_mkldnn=True
        )

    def extract_text_from_crops(self, routed_manifest: list) -> list:
        """
        Takes the routed crop manifest from Model 2, feeds each image crop 
        into PaddleOCR, and extracts recognized text with confidence scores.
        """
        processed_results = []

        for item in routed_manifest:
            crop_path = item.get("crop_path")

            if not crop_path or not os.path.exists(crop_path):
                continue

            # Run PaddleOCR inference on the individual crop chip
            result = self.ocr_engine.ocr(crop_path)

            recognized_texts = []
            total_conf = 0.0
            line_count = 0

            if result and result[0]:
                for line in result[0]:
                    # PaddleOCR v6 layout can return varying tuple lengths; handle safely
                    if len(line) >= 2 and isinstance(line[1], (list, tuple)) and len(line[1]) >= 2:
                        text, confidence = line[1][0], line[1][1]
                    else:
                        text, confidence = str(line[0]), 1.0
                    
                    recognized_texts.append(text)
                    total_conf += float(confidence)
                    line_count += 1

            avg_confidence = (total_conf / line_count) if line_count > 0 else 0.0
            full_text = " ".join(recognized_texts)

            # Store OCR outputs into the manifest item
            item["extracted_text"] = full_text
            item["ocr_confidence"] = float(avg_confidence)
            processed_results.append(item)

        return processed_results