import re

class LandRecordSchemaParser:
    def __init__(self):
        """
        Model 5: Entity Extractor & Schema Mapper.
        Parses raw extracted text strings into structured land record attributes.
        """
        pass

    def parse_document_schema(self, full_pipeline_results: list) -> dict:
        """
        Aggregates text from all bounding box crops and extracts structured 
        fields like Survey Number, Area, and Status.
        """
        combined_text = " ".join([item.get("extracted_text", "") for item in full_pipeline_results])

        # Regex patterns tailored for land record formats (Survey numbers, area units like Hectare/Acre/Guntha)
        survey_pattern = r"(?:गट क्र|Survey No\.?|Sr\.?\s*No\.?)\s*[:\-]?\s*([0-9\/\-]+)"
        area_pattern = r"(?:क्षेत्र|Area|Hectare|Acre|Guntha)\s*[:\-]?\s*([0-9\.]+)"

        survey_matches = re.findall(survey_pattern, combined_text, re.IGNORECASE)
        area_matches = re.findall(area_pattern, combined_text, re.IGNORECASE)

        structured_record = {
            "survey_numbers": list(set(survey_matches)) if survey_matches else ["Not Explicitly Indexed"],
            "detected_areas": area_matches if area_matches else [],
            "raw_text_corpus": combined_text[:500] + "..." if len(combined_text) > 500 else combined_text,
            "total_extracted_blocks": len(full_pipeline_results),
            "status": "Successfully Parsed"
        }

        return structured_record