import json
import os
from datetime import datetime
from pydantic import BaseModel, Field
from typing import List, Optional

# Define the strict Pydantic Schema for frontend data contract
class LandRecordEntitySchema(BaseModel):
    survey_numbers: List[str]
    detected_areas: List[str]
    total_extracted_blocks: int
    status: str
    processed_timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())

class RecordExporter:
    def __init__(self, output_dir: str = "../storage/exports"):
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)

    def validate_and_export(self, structured_data: dict, filename: str = "digitized_record.json") -> str:
        """
        Validates parsed entities against the Pydantic schema and exports 
        the final JSON payload for the frontend dashboard.
        """
        try:
            # 1. Validate data integrity using Pydantic
            validated_record = LandRecordEntitySchema(
                survey_numbers=structured_data.get("survey_numbers", []),
                detected_areas=structured_data.get("detected_areas", []),
                total_extracted_blocks=structured_data.get("total_extracted_blocks", 0),
                status=structured_data.get("status", "Pending")
            )

            # 2. Serialize to JSON output file
            output_path = os.path.join(self.output_dir, filename)
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(validated_record.model_dump_json(indent=4))

            print(f"✓ [Model 6] Record successfully validated and exported to: {output_path}")
            return output_path

        except Exception as e:
            print(f"❌ Validation Error in Model 6: {e}")
            return None