"""Tests for the human-verification rules (flag clearing and certify gate)."""

from ai_pipeline.services.verification_service import (
    HUMAN_TRANSCRIBED,
    apply_corrections,
    missing_required_fields,
)


def _handwritten_field(name: str = "survey_number", label: str = "Survey / Gat Number") -> dict:
    return {
        "field": name,
        "label": label,
        "value": None,
        "validation_status": "unreadable",
        "verification_status": "pending",
        "extraction_method": "rules",
        "warnings": ["handwritten_region", "requires_human_transcription"],
    }


def test_typed_value_clears_the_transcription_flag() -> None:
    field = _handwritten_field()

    corrections = apply_corrections([field], {"survey_number": "706"})

    assert field["value"] == "706"
    assert "requires_human_transcription" not in field["warnings"]
    assert "handwritten_region" in field["warnings"]
    assert HUMAN_TRANSCRIBED in field["warnings"]
    assert field["validation_status"] == "valid"
    assert field["extraction_method"] == "manual"
    assert field["verification_status"] == "approved"
    assert corrections == [
        {"field": "survey_number", "old": None, "new": "706", "label": "Survey / Gat Number"}
    ]


def test_typed_value_drops_the_stale_missing_required_warning() -> None:
    field = {
        "field": "area",
        "label": "Total Land Extent / Area",
        "value": None,
        "validation_status": "missing",
        "verification_status": "pending",
        "extraction_method": "rules",
        "warnings": ["required_field_missing"],
    }

    apply_corrections([field], {"area": "4.33"})

    assert field["value"] == "4.33"
    assert "required_field_missing" not in field["warnings"]
    # Not handwriting, so it is a correction, not a transcription.
    assert HUMAN_TRANSCRIBED not in field["warnings"]
    assert "human_corrected" in field["warnings"]
    assert field["validation_status"] == "valid"
    assert field["extraction_method"] == "manual"


def test_blank_value_keeps_the_transcription_flag() -> None:
    field = _handwritten_field()

    corrections = apply_corrections([field], {"survey_number": "   "})

    assert corrections == []
    assert field["value"] is None
    assert "requires_human_transcription" in field["warnings"]


def test_required_field_blocks_certification_until_filled() -> None:
    fields = [
        _handwritten_field("survey_number", "Survey / Gat Number"),
        _handwritten_field("owner_name", "Primary Landowner Name"),
        {"field": "village", "label": "Village", "value": "Kondaapur", "warnings": []},
    ]
    labels = {
        "survey_number": "Survey / Gat Number",
        "owner_name": "Primary Landowner Name",
        "area": "Total Land Extent / Area",
        "village": "Village",
    }
    required = ["survey_number", "owner_name", "area", "village"]

    # Nothing typed yet: three required entries are empty (area has no row at all).
    assert missing_required_fields(fields, required, labels) == [
        "Survey / Gat Number",
        "Primary Landowner Name",
        "Total Land Extent / Area",
    ]

    apply_corrections(fields, {"survey_number": "706", "owner_name": "Ramaiah"})
    fields.append({"field": "area", "label": "Total Land Extent / Area", "value": "4.33", "warnings": []})

    assert missing_required_fields(fields, required, labels) == []


def test_correction_records_the_previous_value() -> None:
    field = {"field": "village", "label": "Village", "value": "Kondaapur", "warnings": []}

    corrections = apply_corrections([field], {"village": "Kondaapur (Haveli)"})

    assert corrections[0]["old"] == "Kondaapur"
    assert corrections[0]["new"] == "Kondaapur (Haveli)"
    assert field["value"] == "Kondaapur (Haveli)"


def test_unchanged_value_is_not_a_correction() -> None:
    field = {"field": "village", "label": "Village", "value": "Kondaapur", "warnings": []}

    assert apply_corrections([field], {"village": " Kondaapur "}) == []
    assert field["value"] == "Kondaapur"
