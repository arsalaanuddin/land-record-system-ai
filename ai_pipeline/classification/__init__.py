"""Content classification (handwriting detection, document-type models).

Nothing here is a trained model yet; see ``handwriting_detector`` for exactly
what is measured and what is not claimed.
"""

from .handwriting_detector import (
    METHOD,
    THRESHOLD,
    DetectorUnavailable,
    HandwritingSignal,
    combine_page_verdict,
    detect_handwriting,
    merge_page_signals,
)

__all__ = [
    "METHOD",
    "THRESHOLD",
    "DetectorUnavailable",
    "HandwritingSignal",
    "combine_page_verdict",
    "detect_handwriting",
    "merge_page_signals",
]
