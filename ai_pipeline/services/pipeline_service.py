"""Staged document pipeline.

Each stage records its own status, timing and message. Failures are isolated and
reported; a stage that cannot run (missing PyMuPDF/OpenCV/PaddleOCR) is marked
``unavailable`` and the document is routed to human review instead of receiving
invented output.
"""

from __future__ import annotations

import statistics
from pathlib import Path
from typing import Optional

from ..classification.handwriting_detector import (
    METHOD as HANDWRITING_METHOD,
    THRESHOLD as HANDWRITING_THRESHOLD,
    DetectorUnavailable,
    combine_page_verdict,
    detect_handwriting,
    merge_page_signals,
)
from ..config import settings
from ..database import repository as repo
from ..extraction.field_extractor import (
    RuleBasedFieldExtractor,
    classify_document_type_by_keywords,
)
from ..extraction.telangana_fields import ConfigError, load_state_config
from ..ocr.printed_ocr import OcrExecutionError, OcrUnavailable, PaddlePrintedOCR
from ..preprocessing.image_preprocessor import PreprocessError, PreprocessStrategy, load_image, preprocess, save_image
from ..preprocessing.image_quality import assess_image_quality
from ..preprocessing.pdf_processor import (
    PdfEngineUnavailable,
    PdfProcessingError,
    is_pdf,
    render_pdf_pages,
)
from ..schemas.common import ContentType, OcrLine, ValidationStatus, to_jsonable
from ..schemas.document import DocumentStatus, StageResult, StageStatus, utcnow_iso
from ..validation.field_validator import FieldValidator
from . import storage_service
from .record_view import summary_from_fields

STAGE_ORDER = [
    ("pdf_render", "Document ingestion and page rendering"),
    ("preprocess", "Image preprocessing and quality assessment"),
    ("ocr", "Printed-text OCR"),
    ("handwriting_detection", "Handwriting region detection"),
    ("field_extraction", "Semantic field extraction"),
    ("validation", "Field validation"),
]


class PipelineService:
    def __init__(self) -> None:
        self.config = load_state_config(settings.state_config_dir)
        self.extractor = RuleBasedFieldExtractor(self.config)
        self.validator = FieldValidator(self.config)
        self.ocr = PaddlePrintedOCR(lang=settings.paddle_language, enabled=settings.enable_paddle)

    # ------------------------------------------------------------------ helpers
    def _stages(self) -> dict[str, StageResult]:
        return {name: StageResult(name=name) for name, _ in STAGE_ORDER}

    def _persist_stages(self, document_id: str, stages: dict[str, StageResult], status: Optional[str] = None,
                        warnings: Optional[list[str]] = None) -> None:
        values = {"stages": [to_jsonable(stage) for stage in stages.values()]}
        if status:
            values["status"] = status
        if warnings is not None:
            values["warnings"] = warnings
        repo.update_document(document_id, **values)

    def _begin(self, stages: dict[str, StageResult], name: str) -> StageResult:
        stage = stages[name]
        stage.status = StageStatus.RUNNING
        stage.started_at = utcnow_iso()
        return stage

    def _finish(self, stage: StageResult, status: StageStatus, message: Optional[str] = None,
                details: Optional[dict] = None) -> None:
        stage.status = status
        stage.finished_at = utcnow_iso()
        stage.message = message
        stage.details = details or {}

    # --------------------------------------------------------------------- run
    def run(self, document_id: str, enable_denoise: bool = True) -> None:
        document = repo.get_document(document_id)
        if document is None:
            return

        stages = self._stages()
        warnings: list[str] = list(document.get("warnings") or [])

        try:
            pages = self._stage_render(document, stages, warnings)
            self._persist_stages(document_id, stages, DocumentStatus.PROCESSING.value)

            processed_pages = self._stage_preprocess(
                document_id, pages, stages, warnings, enable_denoise=enable_denoise
            )

            lines = self._stage_ocr(document_id, processed_pages, stages, warnings)

            self._stage_handwriting(processed_pages, lines, stages, warnings)
            handwriting_details = stages["handwriting_detection"].details
            handwriting_flagged = bool(
                handwriting_details.get("pagesWithHandwriting")
                or handwriting_details.get("mixedPages")
            )

            # Persist pages once OCR lines and their region types exist.
            repo.add_pages(
                document_id,
                [
                    {
                        "page_number": page["page_number"],
                        "image_path": page["image_path"],
                        "width": page["width"],
                        "height": page["height"],
                        "quality": page.get("quality", {}),
                        "ocr_lines": page.get("ocr_lines", []),
                    }
                    for page in processed_pages
                ],
            )

            fields, document_type = self._stage_extract(lines, document, stages, warnings)
            status = self._stage_validate(
                document_id,
                fields,
                document_type,
                lines,
                stages,
                warnings,
                handwriting_flagged=handwriting_flagged,
            )
            self._persist_stages(document_id, stages, status, warnings)
        except Exception as exc:  # noqa: BLE001 - surfaced as a failed stage
            for stage in stages.values():
                if stage.status in (StageStatus.PENDING, StageStatus.RUNNING):
                    self._finish(stage, StageStatus.SKIPPED, "Aborted after an earlier stage failed")
            warnings.append(f"pipeline_error: {exc}")
            repo.update_document(
                document_id,
                status=DocumentStatus.FAILED.value,
                warnings=warnings,
                stages=[to_jsonable(stage) for stage in stages.values()],
            )

    # ------------------------------------------------------------------ stages
    def _stage_render(self, document: dict, stages: dict[str, StageResult], warnings: list[str]) -> list[dict]:
        stage = self._begin(stages, "pdf_render")
        source = storage_service.resolve_path(document["stored_path"])
        page_output_dir = storage_service.document_page_dir(document["id"])

        try:
            if is_pdf(source):
                rendered = render_pdf_pages(source, page_output_dir, dpi=settings.pdf_dpi)
                pages = [
                    {
                        "page_number": item.page_number,
                        "source_path": item.image_path,
                        "image_path": item.image_path,
                        "width": item.width,
                        "height": item.height,
                        "quality": {},
                    }
                    for item in rendered
                ]
            else:
                image = load_image(source)
                target = storage_service.copy_as_page(source, document["id"], 1)
                height, width = image.shape[:2]
                pages = [
                    {
                        "page_number": 1,
                        "source_path": target,
                        "image_path": target,
                        "width": int(width),
                        "height": int(height),
                        "quality": {},
                    }
                ]
        except PdfEngineUnavailable as exc:
            self._finish(stage, StageStatus.UNAVAILABLE, str(exc))
            warnings.append("pdf_engine_unavailable")
            self._persist_stages(document["id"], stages, DocumentStatus.FAILED.value, warnings)
            raise
        except (PdfProcessingError, PreprocessError) as exc:
            self._finish(stage, StageStatus.FAILED, str(exc))
            warnings.append(f"page_render_failed: {exc}")
            self._persist_stages(document["id"], stages, DocumentStatus.FAILED.value, warnings)
            raise

        self._finish(
            stage,
            StageStatus.COMPLETED,
            f"Rendered {len(pages)} page(s)",
            {"pages": len(pages), "dpi": settings.pdf_dpi},
        )
        repo.update_document(document["id"], total_pages=len(pages))
        document["total_pages"] = len(pages)
        return pages

    def _stage_preprocess(
        self,
        document_id: str,
        pages: list[dict],
        stages: dict[str, StageResult],
        warnings: list[str],
        enable_denoise: bool = True,
    ) -> list[dict]:
        stage = self._begin(stages, "preprocess")
        derived_dir = storage_service.document_page_dir(document_id) / "derived"
        processed: list[dict] = []
        failures = 0

        for page in pages:
            quality = {}
            try:
                quality = assess_image_quality(Path(page["source_path"]))
            except Exception as exc:  # noqa: BLE001 - quality is advisory
                warnings.append(f"quality_assessment_failed_page_{page['page_number']}: {exc}")

            image_path = Path(page["source_path"])
            try:
                image = load_image(image_path)
                enhanced, angle = preprocess(
                    image, PreprocessStrategy.PRINTED, denoise=enable_denoise
                )
                target = derived_dir / f"page-{page['page_number']:04d}.png"
                save_image(target, enhanced)
                image_path = target
                quality["skew_angle_degrees"] = round(angle, 2)
            except PreprocessError as exc:
                failures += 1
                warnings.append(f"preprocess_unavailable_page_{page['page_number']}: {exc}")

            if quality.get("warnings"):
                warnings.extend(f"page_{page['page_number']}_{w}" for w in quality["warnings"])

            processed.append(
                {
                    **page,
                    "image_path": storage_service.relative_path(image_path),
                    "quality": quality,
                    "ocr_lines": [],
                }
            )

        if failures and failures == len(pages):
            self._finish(
                stage,
                StageStatus.UNAVAILABLE,
                "OpenCV preprocessing unavailable; using original pages",
                {"denoise": enable_denoise},
            )
        else:
            self._finish(
                stage,
                StageStatus.COMPLETED,
                f"Preprocessed {len(pages) - failures}/{len(pages)} page(s)"
                + ("" if enable_denoise else " without denoising (disabled for this upload)"),
                {"preprocessed": len(pages) - failures, "failed": failures, "denoise": enable_denoise},
            )
        return processed

    def _stage_ocr(
        self, document_id: str, pages: list[dict], stages: dict[str, StageResult], warnings: list[str]
    ) -> list[OcrLine]:
        stage = self._begin(stages, "ocr")
        if not self.ocr.is_available():
            reason = self.ocr.load_error or "OCR engine unavailable"
            self._finish(stage, StageStatus.UNAVAILABLE, reason, self.ocr.describe())
            warnings.append("ocr_engine_unavailable")
            return []

        all_lines: list[OcrLine] = []
        page_failures = 0
        for page in pages:
            image_path = storage_service.resolve_path(page["image_path"])
            try:
                lines = self.ocr.recognise_page(image_path, page["page_number"])
            except (OcrUnavailable, OcrExecutionError) as exc:
                page_failures += 1
                warnings.append(f"ocr_failed_page_{page['page_number']}: {exc}")
                continue
            page["ocr_lines"] = [to_jsonable(line) for line in lines]
            all_lines.extend(lines)

        if page_failures == len(pages) and pages:
            self._finish(stage, StageStatus.FAILED, "OCR failed on every page")
        else:
            average = (
                statistics.mean([l.confidence for l in all_lines if l.confidence is not None])
                if any(l.confidence is not None for l in all_lines)
                else None
            )
            self._finish(
                stage,
                StageStatus.COMPLETED,
                f"Recognised {len(all_lines)} line(s) across {len(pages)} page(s)",
                {
                    **self.ocr.describe(),
                    "lines": len(all_lines),
                    "averageConfidence": None if average is None else round(float(average), 4),
                    "pageFailures": page_failures,
                },
            )
        return all_lines

    def _stage_handwriting(
        self,
        pages: list[dict],
        lines: list[OcrLine],
        stages: dict[str, StageResult],
        warnings: list[str],
    ) -> None:
        """Flag handwritten regions from measured stroke geometry.

        The score is an uncalibrated heuristic (see ``classification/
        handwriting_detector.py``); the stage says so in its details and every
        downstream record carries the warning ``handwriting_heuristic_uncalibrated``.
        """
        stage = self._begin(stages, "handwriting_detection")
        page_reports: list[dict] = []
        handwritten_lines = 0
        printed_lines = 0
        uncertain_lines = 0
        pages_with_handwriting: list[int] = []
        mixed_pages: list[int] = []
        # The OCR engine's own reading of each handwriting-flagged line. It is
        # unverified text, offered to the reviewer as a starting point and never
        # promoted to a field value automatically.
        candidates: list[dict] = []

        for page in pages:
            page_lines = [line for line in lines if line.page == page["page_number"]]
            try:
                image = load_image(storage_service.resolve_path(page["image_path"]))
            except PreprocessError as exc:
                warnings.append(
                    f"handwriting_detection_skipped_page_{page['page_number']}: {exc}"
                )
                continue

            try:
                page_signal = detect_handwriting(image)
                line_signals = []
                for line in page_lines:
                    if line.bbox is None:
                        continue
                    signal = detect_handwriting(image, line.bbox)
                    line.content_type = signal.content_type
                    line.handwriting_score = signal.score
                    line_signals.append(signal)
                    if signal.content_type is ContentType.HANDWRITTEN:
                        handwritten_lines += 1
                        if line.text.strip():
                            candidates.append(
                                {
                                    "page": line.page,
                                    "text": line.text.strip(),
                                    "ocrConfidence": line.confidence,
                                    "bbox": None if line.bbox is None else line.bbox.model_dump(),
                                    "handwritingScore": (
                                        None if signal.score is None else round(signal.score, 4)
                                    ),
                                }
                            )
                    elif signal.content_type is ContentType.PRINTED:
                        printed_lines += 1
                    elif signal.score is not None:
                        uncertain_lines += 1
            except DetectorUnavailable as exc:
                self._finish(stage, StageStatus.UNAVAILABLE, str(exc))
                warnings.append("handwriting_detector_unavailable")
                return

            if line_signals:
                verdict = combine_page_verdict(page_signal, merge_page_signals(line_signals))
            else:
                # Handwriting often yields no OCR line at all; trust the page measurement.
                verdict = page_signal
            page["content_type"] = verdict.content_type.value
            page["ocr_lines"] = [to_jsonable(line) for line in page_lines]

            if verdict.content_type is ContentType.HANDWRITTEN:
                pages_with_handwriting.append(page["page_number"])
            elif verdict.content_type is ContentType.MIXED:
                mixed_pages.append(page["page_number"])

            page_reports.append(
                {
                    "page": page["page_number"],
                    **verdict.as_dict(),
                    "pageSignal": page_signal.as_dict(),
                    "lineCount": len(page_lines),
                    "handwrittenLines": sum(
                        1 for signal in line_signals
                        if signal.content_type is ContentType.HANDWRITTEN
                    ),
                }
            )

        details = {
            "method": HANDWRITING_METHOD,
            "calibrated": False,
            "threshold": HANDWRITING_THRESHOLD,
            "notice": (
                "Stroke-geometry heuristic, not a trained or calibrated classifier. "
                "No labelled Telangana handwriting data exists to validate it."
            ),
            "pages": page_reports,
            "pagesWithHandwriting": pages_with_handwriting,
            "mixedPages": mixed_pages,
            "handwrittenLines": handwritten_lines,
            "printedLines": printed_lines,
            "uncertainLines": uncertain_lines,
            "candidates": candidates[:200],
        }

        flagged = sorted(set(pages_with_handwriting + mixed_pages))
        if flagged:
            message = (
                f"Handwriting-like regions on page(s) {', '.join(str(p) for p in flagged)} "
                f"({handwritten_lines} line(s)); heuristic, uncalibrated"
            )
            warnings.append("handwriting_heuristic_uncalibrated")
            warnings.append("handwriting_detected_pages_" + ",".join(str(page) for page in flagged))
        else:
            message = "No handwriting-like regions above the heuristic threshold"

        self._finish(stage, StageStatus.COMPLETED, message, details)

    def _stage_extract(
        self, lines: list[OcrLine], document: dict, stages: dict[str, StageResult], warnings: list[str]
    ) -> tuple[dict, str]:
        stage = self._begin(stages, "field_extraction")
        full_text = "\n".join(line.normalised() for line in lines)

        declared = (document.get("declared_document_type") or "").strip()
        method = "declared"
        document_type: Optional[str] = None
        if declared in self.config.document_types:
            document_type = declared
        else:
            document_type, score = classify_document_type_by_keywords(full_text, self.config)
            method = "keyword_rules" if document_type else "none"
            if document_type and score:
                warnings.append(
                    f"document_type_inferred_by_keywords:{score:.2f} (no trained classifier yet)"
                )

        if not document_type:
            document_type = "other" if full_text else "unknown"
            method = "none"

        fields = self.extractor.extract(lines)
        self._finish(
            stage,
            StageStatus.COMPLETED,
            f"Extracted {len(fields)} field(s) using rule-based matching",
            {
                "fields": len(fields),
                "method": "rules",
                "documentType": document_type,
                "documentTypeMethod": method,
            },
        )
        repo.update_document(
            document["id"],
            document_type=document_type,
            extraction_method="rules" if fields else "none",
        )
        return fields, document_type

    def _stage_validate(
        self,
        document_id: str,
        fields: dict,
        document_type: str,
        lines: list[OcrLine],
        stages: dict[str, StageResult],
        warnings: list[str],
        handwriting_flagged: bool = False,
    ) -> str:
        stage = self._begin(stages, "validation")
        outcome = self.validator.validate(fields, document_type)

        if handwriting_flagged:
            # A required value that was not machine-read on a page carrying
            # handwritten regions is offered to the reviewer as a transcription
            # task: the row exists, the value stays null until a human types it.
            for field_value in outcome.fields:
                if field_value.is_present:
                    continue
                for warning in ("handwriting_suspected", "requires_human_transcription"):
                    if warning not in field_value.warnings:
                        field_value.warnings.append(warning)
                field_value.content_type = ContentType.HANDWRITTEN
                field_value.validation_status = ValidationStatus.UNREADABLE

        field_dicts = [to_jsonable(field) for field in outcome.fields]

        summary = summary_from_fields(field_dicts)

        # Local duplicate detection on survey number only.
        survey = summary.get("surveyNumber")
        duplicate_id = repo.find_duplicate_survey(survey, exclude_id=document_id) if survey else None
        outcome.summary["duplicateCheck"] = {
            "isDuplicate": bool(duplicate_id),
            "duplicateWithId": duplicate_id,
            "message": (
                f"Survey number already present in record {duplicate_id}"
                if duplicate_id
                else ("No duplicate survey number in the local database" if survey else "Survey number not available")
            ),
        }
        if duplicate_id:
            warnings.append(f"duplicate_survey_number:{duplicate_id}")

        confidence = (
            statistics.mean([l.confidence for l in lines if l.confidence is not None])
            if any(l.confidence is not None for l in lines)
            else None
        )

        repo.replace_fields(document_id, field_dicts)

        passed = bool(outcome.summary.get("passed")) and bool(lines) and not handwriting_flagged
        if handwriting_flagged:
            # A detected handwritten region cannot be certified without a human
            # transcription, so the document never auto-passes on rules alone.
            note = "Handwritten regions detected; human transcription required before verification"
            if note not in outcome.summary.setdefault("warnings", []):
                outcome.summary["warnings"].append(note)
            outcome.summary["handwritingReviewRequired"] = True
        outcome.summary["passed"] = passed
        status = DocumentStatus.PROCESSED.value if passed else DocumentStatus.NEEDS_REVIEW.value

        repo.update_document(
            document_id,
            summary=summary,
            validation=outcome.summary,
            overall_confidence=None if confidence is None else round(float(confidence), 4),
            status=status,
            warnings=warnings,
        )

        details = {
            "fields": len(field_dicts),
            "errors": len(outcome.summary.get("errors", [])),
            "warnings": len(outcome.summary.get("warnings", [])),
            "passed": passed,
        }
        self._finish(stage, StageStatus.COMPLETED, "Validation complete", details)
        # Field values are persisted separately; keep the stage view small.
        stages["validation"].details = details
        return status


def run_pipeline(document_id: str, enable_denoise: bool = True) -> None:
    """Entry point used by FastAPI background tasks."""
    try:
        PipelineService().run(document_id, enable_denoise=enable_denoise)
    except ConfigError as exc:
        repo.update_document(
            document_id,
            status=DocumentStatus.FAILED.value,
            warnings=[*((repo.get_document(document_id) or {}).get("warnings") or []), f"config_error: {exc}"],
        )
