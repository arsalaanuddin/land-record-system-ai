import os
import cv2
from preprocessor import preprocess_image
from model1_yolo_layout import YOLOLayoutAnalyzer
from model2_language_id import LanguageIdentifier
from model3_paddle_ocr import OCRTextExtractor
from model4_handwriting import HandwritingRecognizer
from model5_parser import LandRecordSchemaParser
from model6_exporter import RecordExporter

def run_complete_6_stage_pipeline():
    image_path = "../storage/scans/26015.jpg"
    
    if not os.path.exists(image_path):
        print(f"Error: Test image not found at {image_path}.")
        return

    print("==================================================")
    print("🚀 Executing Complete 6-Stage Land Record AI Pipeline")
    print("==================================================")

    # 1. Preprocessing
    cleaned_img = preprocess_image(image_path)
    
    # 2. Model 1: Layout Segmentation
    analyzer = YOLOLayoutAnalyzer() 
    raw_crops = analyzer.process_and_crop_layout(cleaned_img, output_crop_dir="../storage/scans/crops")
    print(f"✓ [Model 1] Segmented {len(raw_crops)} layout regions.")

    # 3. Model 2: Script Routing
    script_router = LanguageIdentifier(default_lang="mr")
    routed_crops = script_router.route_script(raw_crops)
    print("✓ [Model 2] Script routing tags assigned.")

    # 4. Model 3: PaddleOCR Text Extraction
    ocr_extractor = OCRTextExtractor()
    ocr_results = ocr_extractor.extract_text_from_crops(routed_crops)
    print("✓ [Model 3] Printed text extracted.")

    # 5. Model 4: Handwriting Recognition
    hw_recognizer = HandwritingRecognizer()
    final_crops = hw_recognizer.extract_handwriting(ocr_results)
    print("✓ [Model 4] Handwriting processed.")

    # 6. Model 5: Schema Parser & Entity Extraction
    schema_parser = LandRecordSchemaParser()
    structured_json = schema_parser.parse_document_schema(final_crops)
    print("✓ [Model 5] Entities extracted and mapped.")

    # 7. Model 6: Pydantic Validation & Exporter
    exporter = RecordExporter()
    export_path = exporter.validate_and_export(structured_json)

    print("\n==================================================")
    print(f"🎉 Full Pipeline Complete! JSON ready at: {export_path}")
    print("==================================================")

if __name__ == "__main__":
    run_complete_6_stage_pipeline()