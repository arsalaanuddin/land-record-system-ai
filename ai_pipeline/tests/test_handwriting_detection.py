"""Handwriting-detector tests.

The synthetic fixtures below are drawn in the test itself: one imitates regular
typeset text (constant stroke weight, equal glyph boxes on a shared baseline),
the other imitates hand-drawn strokes (varying thickness, uneven glyph sizes,
wobbly baselines). They test the detector's behaviour — that it separates these
two constructed extremes and that it refuses to score unmeasurable regions —
not its real-world accuracy, which is unmeasured (no labelled corpus).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from ai_pipeline.classification.handwriting_detector import (
    THRESHOLD,
    HandwritingSignal,
    _cv2,
    combine_page_verdict,
    detect_handwriting,
    merge_page_signals,
)
from ai_pipeline.extraction.field_extractor import RuleBasedFieldExtractor
from ai_pipeline.extraction.telangana_fields import load_state_config
from ai_pipeline.schemas.common import ContentType, OcrLine
from ai_pipeline.config import settings
from ai_pipeline.validation.field_validator import FieldValidator

FIXTURE = Path(__file__).parent / "fixtures" / "telugu_printed_sample.png"


def _printed_page() -> np.ndarray:
    cv2 = _cv2()
    image = np.full((320, 640, 3), 255, np.uint8)
    for row in range(4):
        y = 60 + row * 60
        for col in range(8):
            x = 30 + col * 75
            cv2.rectangle(image, (x, y), (x + 50, y + 28), (0, 0, 0), 2)
    return image


def _handwritten_page() -> np.ndarray:
    """Rows of marks drawn by hand: uneven glyph sizes, pen weights and baselines.

    This is a structural simulation of hand-drawn rows (the geometry a detector
    can measure), not a photograph of real handwriting.
    """
    cv2 = _cv2()
    rng = np.random.default_rng(7)
    image = np.full((320, 640, 3), 255, np.uint8)
    for row in range(4):
        for col in range(7):
            x = 30 + col * 80 + int(rng.integers(-10, 11))
            y = 70 + row * 60 + int(rng.integers(-18, 19))
            height = int(rng.integers(10, 90))
            width = int(rng.integers(6, 34))
            weight = int(rng.integers(1, 9))
            cv2.rectangle(image, (x, y), (x + width, y + height), (0, 0, 0), weight)
    return image


def test_regular_typeset_like_strokes_are_not_flagged() -> None:
    signal = detect_handwriting(_printed_page())
    assert signal.content_type is ContentType.PRINTED
    assert signal.score is not None and signal.score < THRESHOLD
    assert signal.calibrated is False
    assert signal.method == "heuristic_cv_v1"


def test_irregular_hand_drawn_strokes_are_flagged() -> None:
    signal = detect_handwriting(_handwritten_page())
    assert signal.content_type is ContentType.HANDWRITTEN
    assert signal.score is not None and signal.score >= THRESHOLD
    assert signal.components > 0
    assert signal.reasons, "a flagged region must explain which measurements fired"


def test_blank_region_is_uncertain_without_a_score() -> None:
    cv2 = _cv2()
    blank = np.full((120, 240, 3), 255, np.uint8)
    signal = detect_handwriting(blank)
    assert signal.content_type is ContentType.UNCERTAIN
    assert signal.score is None
    assert signal.reasons

    tiny = np.full((40, 40, 3), 255, np.uint8)
    cv2.rectangle(tiny, (5, 5), (12, 30), (0, 0, 0), 2)
    assert detect_handwriting(tiny).score is None


def test_bbox_crop_is_measured_on_its_own() -> None:
    from ai_pipeline.schemas.common import BBox

    image = _printed_page()
    whole = detect_handwriting(image)
    region = detect_handwriting(image, BBox(x=25, y=55, width=600, height=45))
    assert region.score is not None
    assert region.content_type is ContentType.PRINTED
    assert region.components < whole.components


def test_handwritten_field_is_not_accepted_as_a_value() -> None:
    config = load_state_config(settings.state_config_dir)
    extractor = RuleBasedFieldExtractor(config)
    handwritten_line = OcrLine(
        text="సర్వే నంబర్ 142/బి",
        confidence=0.94,
        page=1,
        bbox=None,
        content_type=ContentType.HANDWRITTEN,
        handwriting_score=0.71,
    )
    fields = extractor.extract([handwritten_line])
    assert "survey_number" in fields, "the rule must still report that the entry exists"

    field = fields["survey_number"]
    assert field.value is None, "handwriting must not be accepted as a machine-read value"
    assert field.original_text == "సర్వే నంబర్ 142/బి"
    assert "handwritten_region" in field.warnings
    assert "requires_human_transcription" in field.warnings
    assert field.validation_status.value == "unreadable"
    assert field.content_type is ContentType.HANDWRITTEN
    assert field.handwriting_score == pytest.approx(0.71)

    # Validation keeps the unreadable status instead of downgrading it to "missing".
    outcome = FieldValidator(config).validate({"survey_number": field}, "pahani")
    assert field.validation_status.value == "unreadable"
    assert any("handwritten entry needs human transcription" in w for w in outcome.summary["warnings"])
    assert any("Required field missing" in error for error in outcome.summary["errors"])


def test_printed_field_still_carries_a_value() -> None:
    config = load_state_config(settings.state_config_dir)
    extractor = RuleBasedFieldExtractor(config)
    printed_line = OcrLine(
        text="సర్వే నంబర్ 142/బి",
        confidence=0.94,
        page=1,
        bbox=None,
        content_type=ContentType.PRINTED,
        handwriting_score=0.1,
    )
    field = extractor.extract([printed_line])["survey_number"]
    assert field.value is not None
    assert field.content_type is ContentType.PRINTED
    assert "handwritten_region" not in field.warnings


def test_page_verdict_reports_mixed_regions() -> None:
    handwritten = detect_handwriting(_handwritten_page())
    printed = detect_handwriting(_printed_page())
    assert handwritten.content_type is ContentType.HANDWRITTEN
    assert printed.content_type is ContentType.PRINTED
    merged = merge_page_signals([handwritten, printed])
    assert merged.content_type is ContentType.MIXED
    assert merged.score is not None


def test_handwritten_page_signal_is_not_overruled_by_printed_line_boxes() -> None:
    """A handwritten page whose few OCR boxes look printed is still flagged."""
    page = HandwritingSignal(content_type=ContentType.HANDWRITTEN, score=0.78)
    lines = HandwritingSignal(content_type=ContentType.PRINTED, score=0.02)
    merged = combine_page_verdict(page, lines)
    assert merged.content_type is ContentType.MIXED
    assert merged.score == pytest.approx(0.78)

    both = combine_page_verdict(page, HandwritingSignal(content_type=ContentType.HANDWRITTEN, score=0.61))
    assert both.content_type is ContentType.HANDWRITTEN

    printed = combine_page_verdict(
        HandwritingSignal(content_type=ContentType.PRINTED, score=0.03),
        HandwritingSignal(content_type=ContentType.PRINTED, score=0.05),
    )
    assert printed.content_type is ContentType.PRINTED


def test_real_printed_fixture_is_not_flagged() -> None:
    """A real printed Telugu scan must not be reported as handwriting."""
    if not FIXTURE.exists():
        pytest.skip("Telugu OCR fixture missing")
    cv2 = _cv2()
    image = cv2.imread(str(FIXTURE), cv2.IMREAD_COLOR)
    if image is None:
        pytest.skip("Telugu OCR fixture could not be decoded")
    signal = detect_handwriting(image)
    assert signal.calibrated is False
    if signal.score is None:
        pytest.skip("fixture had too little ink to measure")
    assert signal.content_type is not ContentType.HANDWRITTEN, signal.as_dict()


def test_pipeline_offers_handwritten_ocr_text_as_review_candidates(tmp_path, monkeypatch) -> None:
    """Raw OCR of a handwritten line is exposed as unverified text, never a value."""
    from ai_pipeline.preprocessing.image_preprocessor import save_image
    from ai_pipeline.schemas.common import BBox
    from ai_pipeline.schemas.document import StageResult
    from ai_pipeline.services import pipeline_service as pipeline_module
    from ai_pipeline.services.pipeline_service import PipelineService
    from ai_pipeline.services.record_view import to_record_view

    path = tmp_path / "page.png"
    save_image(path, _handwritten_page())
    monkeypatch.setattr(
        pipeline_module.storage_service, "resolve_path", lambda value: Path(value)
    )

    service = PipelineService()
    stages = {name: StageResult(name=name) for name, _ in pipeline_module.STAGE_ORDER}
    page = {
        "page_number": 1,
        "image_path": str(path),
        "width": 640,
        "height": 320,
        "quality": {},
        "ocr_lines": [],
    }
    lines = [
        OcrLine(
            text="706 299B 4.33",
            confidence=0.41,
            page=1,
            bbox=BBox(x=0, y=0, width=640, height=320),
        )
    ]

    service._stage_handwriting([page], lines, stages, [])

    details = stages["handwriting_detection"].details
    assert details["calibrated"] is False
    assert [candidate["text"] for candidate in details["candidates"]] == ["706 299B 4.33"]

    document = {
        "id": "LRD-1",
        "status": "needs_review",
        "stages": [{"name": "handwriting_detection", "details": details}],
    }
    view = to_record_view(document, [])
    assert view["handwriting"]["candidates"][0]["text"] == "706 299B 4.33"
