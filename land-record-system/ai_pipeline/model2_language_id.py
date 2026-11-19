import os
import cv2
import numpy as np

class LanguageIdentifier:
    def __init__(self, default_lang: str = "mr"):
        """
        Model 2: Language & Script Identification Router.
        Tags crop regions with script metadata (e.g., 'mr' for Marathi/Devanagari, 
        'en' for English, or 'num' for numerical survey columns).
        """
        self.default_lang = default_lang  # Default to Marathi ('mr') for regional land records

    def route_script(self, crop_manifest: list) -> list:
        """
        Takes the crop manifest from Model 1, analyzes each layout region, 
        and assigns a script routing tag for downstream OCR (Model 3 & 4).
        """
        routed_manifest = []

        for item in crop_manifest:
            layout_type = item.get("layout_type", "text")
            
            # Intelligent routing rules based on document layout structure
            if layout_type in ["table", "cell"]:
                # Tables in land records contain survey numbers and revenue data
                item["language_tag"] = "mr_num"  # Devanagari text + Numeric digits
            elif layout_type == "stamp" or layout_type == "header":
                # Official stamps/headers are often bilingual (English & Regional)
                item["language_tag"] = "en_mr"
            else:
                # Standard paragraph / handwritten margin notes
                item["language_tag"] = self.default_lang  # 'mr' (Marathi / Devanagari script)

            # Pass along the updated item manifest
            routed_manifest.append(item)

        return routed_manifest