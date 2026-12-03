"""Handwriting detection from stroke geometry (no trained model).

This detector is deterministic computer vision, not a learned classifier. Typeset
text is regular: stroke width is nearly constant, glyph heights are similar and
glyphs sit on a shared baseline. Hand-drawn writing varies on all three. The
detector measures that variation over the ink components of a region and combines
the measurements into a *handwriting-likeness score* in ``[0, 1]``.

What the score is and is not
----------------------------
It is a heuristic index built from three bounded features with fixed weights. It
is **not** a calibrated probability: no labelled Telangana handwriting corpus
exists in this repository, so nothing here is fitted, validated or measured
against ground truth. Every signal therefore reports ``calibrated: false`` and
the pipeline records a matching warning. Treat the flag as a triage hint for a
human, never as evidence.

The detector never produces text. Recognition is the job of
``ocr/handwriting_ocr.py``, which reports unavailability instead of guessing.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

import numpy as np

from ..schemas.common import BBox, ContentType

METHOD = "heuristic_cv_v1"

#: Score at or above this is reported as handwritten.
THRESHOLD = 0.55
#: Scores in [MIXED_FLOOR, THRESHOLD) are reported as uncertain.
MIXED_FLOOR = 0.40
#: Fewer usable ink components than this cannot be classified at all.
MIN_COMPONENTS = 8

#: feature -> (weight, low, high). The measured value is ramped from ``low``
#: (0.0 contribution) to ``high`` (full weight) before weighting. The bounds are
#: priors chosen from the geometry described in the module docstring, not fitted
#: on a labelled dataset. Glyph-height variation carries the smallest weight
#: because printed Telugu already mixes tall matras with short marks.
FEATURES: dict[str, tuple[float, float, float]] = {
    "baseline_jitter": (0.40, 0.06, 0.25),
    "stroke_width_cv": (0.35, 0.15, 0.45),
    "height_cv": (0.25, 0.30, 0.70),
}


class DetectorUnavailable(RuntimeError):
    """OpenCV is not installed, so region geometry cannot be measured."""


@dataclass
class HandwritingSignal:
    """One region's handwriting evidence. ``score`` is ``None`` when unmeasurable."""

    content_type: ContentType
    score: Optional[float]
    features: dict[str, float] = field(default_factory=dict)
    reasons: list[str] = field(default_factory=list)
    components: int = 0
    method: str = METHOD
    threshold: float = THRESHOLD
    calibrated: bool = False

    def as_dict(self) -> dict:
        return {
            "contentType": self.content_type.value,
            "score": None if self.score is None else round(self.score, 4),
            "features": {name: round(value, 4) for name, value in self.features.items()},
            "reasons": self.reasons,
            "components": self.components,
            "method": self.method,
            "threshold": self.threshold,
            "calibrated": self.calibrated,
        }


def _cv2():
    try:
        import cv2  # type: ignore
    except ImportError as exc:  # pragma: no cover - depends on environment
        raise DetectorUnavailable(
            "OpenCV is not installed; handwriting detection is unavailable."
        ) from exc
    return cv2


def _ramp(value: float, low: float, high: float) -> float:
    if high <= low:
        return 0.0
    return float(min(1.0, max(0.0, (value - low) / (high - low))))


def _crop(image: np.ndarray, bbox: Optional[BBox]) -> np.ndarray:
    if bbox is None:
        return image
    height, width = image.shape[:2]
    x0 = int(max(0, min(width - 1, round(bbox.x))))
    y0 = int(max(0, min(height - 1, round(bbox.y))))
    x1 = int(max(x0 + 1, min(width, round(bbox.x + bbox.width))))
    y1 = int(max(y0 + 1, min(height, round(bbox.y + bbox.height))))
    return image[y0:y1, x0:x1]


def _ink_mask(gray: np.ndarray, cv2) -> np.ndarray:
    """Binary mask with ink as 255, robust to dark or light backgrounds."""
    _, mask = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    if mask.mean() > 127:  # more than half the region marked as ink: invert
        mask = cv2.bitwise_not(mask)
    return mask


def _component_stats(mask: np.ndarray, cv2) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Return (labels, stats, per-label pixel counts, per-label stroke-width sums)."""
    _, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    dist = cv2.distanceTransform(mask, cv2.DIST_L2, 3)
    area_total = np.bincount(labels.ravel(), minlength=labels.max() + 1)
    stroke_sum = np.bincount(labels.ravel(), weights=dist.ravel().astype(np.float64), minlength=labels.max() + 1)
    return labels, stats, area_total, stroke_sum


def _baseline_jitter(boxes: list[tuple[int, int, int, int]]) -> float:
    """Median glyph bottom-edge deviation from its text line's baseline, in line heights."""
    rows: list[dict] = []
    for x, y, w, h in sorted(boxes, key=lambda box: box[1]):
        placed = False
        for row in rows:
            overlap = min(y + h, row["bottom"]) - max(y, row["top"])
            if overlap > 0.5 * min(h, row["bottom"] - row["top"]):
                row["boxes"].append((x, y, w, h))
                row["top"] = min(row["top"], y)
                row["bottom"] = max(row["bottom"], y + h)
                placed = True
                break
        if not placed:
            rows.append({"top": y, "bottom": y + h, "boxes": [(x, y, w, h)]})

    deviations: list[float] = []
    for row in rows:
        if len(row["boxes"]) < 2:
            continue
        bottoms = np.array([box[1] + box[3] for box in row["boxes"]], dtype=np.float64)
        heights = np.array([box[3] for box in row["boxes"]], dtype=np.float64)
        median_height = float(np.median(heights)) or 1.0
        deviations.append(float(np.median(np.abs(bottoms - np.median(bottoms))) / median_height))
    return float(np.median(deviations)) if deviations else 0.0


def _cv(values: np.ndarray) -> float:
    mean = float(np.mean(values))
    if mean <= 0:
        return 0.0
    return float(np.std(values) / mean)


def detect_handwriting(image: np.ndarray, bbox: Optional[BBox] = None) -> HandwritingSignal:
    """Measure handwriting-likeness of ``image`` (or of ``bbox`` inside it).

    Returns ``content_type=uncertain`` with ``score=None`` when the region has too
    little ink to measure. Never raises for ordinary unreadable regions.
    """
    cv2 = _cv2()
    region = _crop(image, bbox)
    if region.size == 0 or min(region.shape[:2]) < 3:
        return HandwritingSignal(
            content_type=ContentType.UNCERTAIN,
            score=None,
            reasons=["region_too_small"],
        )
    gray = region if region.ndim == 2 else cv2.cvtColor(region, cv2.COLOR_BGR2GRAY)
    region_height, region_width = gray.shape[:2]
    mask = _ink_mask(gray, cv2)

    labels, stats, areas, stroke_sums = _component_stats(mask, cv2)

    kept_labels: list[int] = []
    boxes: list[tuple[int, int, int, int]] = []
    widths: list[float] = []
    heights: list[float] = []
    for label in range(1, len(stats)):
        x, y, w, h, area = (int(value) for value in stats[label])
        if area < 8 or w < 2 or h < 3:
            continue
        if h > 0.75 * region_height or w > 0.95 * region_width:
            continue
        kept_labels.append(label)
        boxes.append((x, y, w, h))
        heights.append(float(h))
        widths.append(2.0 * stroke_sums[label] / max(1.0, float(areas[label])))

    if len(kept_labels) < MIN_COMPONENTS:
        return HandwritingSignal(
            content_type=ContentType.UNCERTAIN,
            score=None,
            reasons=[f"too_little_ink ({len(kept_labels)} components)"],
            components=len(kept_labels),
        )

    features = {
        "stroke_width_cv": _cv(np.array(widths, dtype=np.float64)),
        "height_cv": _cv(np.array(heights, dtype=np.float64)),
        "baseline_jitter": _baseline_jitter(boxes),
    }

    score = 0.0
    reasons: list[str] = []
    for name, (weight, low, high) in FEATURES.items():
        contribution = _ramp(features[name], low, high)
        score += weight * contribution
        if contribution >= 0.5:
            reasons.append(f"{name} {features[name]:.3f} above the typeset range ({low}-{high})")
    score = float(min(1.0, max(0.0, score)))

    if score >= THRESHOLD:
        content_type = ContentType.HANDWRITTEN
    elif score >= MIXED_FLOOR:
        content_type = ContentType.UNCERTAIN
    else:
        content_type = ContentType.PRINTED

    return HandwritingSignal(
        content_type=content_type,
        score=score,
        features=features,
        reasons=reasons,
        components=len(kept_labels),
    )


def combine_page_verdict(
    page_signal: HandwritingSignal, line_verdict: HandwritingSignal
) -> HandwritingSignal:
    """Reconcile whole-page measurement with the per-line verdict.

    They answer different questions: the page measurement sees all ink (including
    handwriting no OCR line covers), the line verdict sees only recognised text
    boxes. A handwritten page signal therefore must not be overruled by printed
    line boxes.
    """
    kinds = {page_signal.content_type, line_verdict.content_type}
    if kinds == {ContentType.HANDWRITTEN}:
        content_type = ContentType.HANDWRITTEN
    elif ContentType.HANDWRITTEN in kinds:
        content_type = ContentType.MIXED
    elif kinds == {ContentType.PRINTED}:
        content_type = ContentType.PRINTED
    elif ContentType.MIXED in kinds:
        content_type = ContentType.MIXED
    else:
        content_type = ContentType.UNCERTAIN

    scores = [s for s in (page_signal.score, line_verdict.score) if s is not None]
    return HandwritingSignal(
        content_type=content_type,
        score=max(scores) if scores else None,
        features=page_signal.features or line_verdict.features,
        reasons=page_signal.reasons or line_verdict.reasons,
        components=page_signal.components + line_verdict.components,
    )


def merge_page_signals(signals: list[HandwritingSignal]) -> HandwritingSignal:
    """Combine line-level signals for one page into a page-level verdict."""
    scored = [signal for signal in signals if signal.score is not None]
    if not scored:
        return HandwritingSignal(
            content_type=ContentType.UNCERTAIN,
            score=None,
            reasons=["no_measurable_regions"],
        )
    handwritten = [s for s in scored if s.content_type == ContentType.HANDWRITTEN]
    printed = [s for s in scored if s.content_type == ContentType.PRINTED]
    if handwritten and printed:
        content_type = ContentType.MIXED
    elif handwritten:
        content_type = ContentType.HANDWRITTEN
    elif printed:
        content_type = ContentType.PRINTED
    else:
        content_type = ContentType.UNCERTAIN

    best = max(scored, key=lambda signal: signal.score or 0.0)
    features: dict[str, float] = {}
    for name in FEATURES:
        values = [signal.features[name] for signal in scored if name in signal.features]
        if values:
            features[name] = float(np.median(values))
    return HandwritingSignal(
        content_type=content_type,
        score=best.score,
        features=features,
        reasons=best.reasons,
        components=sum(signal.components for signal in scored),
    )
