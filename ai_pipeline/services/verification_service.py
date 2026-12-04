"""Rules applied when an officer submits a review decision.

Two rules live here so they can be tested without an HTTP client:

* An officer-typed value replaces the handwriting placeholder. The
  ``requires_human_transcription`` and ``required_field_missing`` warnings are
  dropped and ``human_transcribed`` is recorded, so the review screen stops
  asking for a transcription that has already happened and stops flagging a
  field the officer has since filled. A blank value changes nothing.
* Certification is refused while a required field is still empty.

Nothing here invents a value: the officer's own text is stored, and the OCR
confidence of the original (unreadable) region is left ``None``.
"""

from __future__ import annotations

from typing import Mapping, Optional

#: Flags that mean "a human still has to type this".
TRANSCRIPTION_WARNINGS = ("requires_human_transcription", "handwriting_suspected")
#: Set by validation while a required field is empty; stale once one is typed.
MISSING_REQUIRED = "required_field_missing"
#: All of these describe an empty value, so they go away when a value arrives.
STALE_MISSING_WARNINGS = (*TRANSCRIPTION_WARNINGS, MISSING_REQUIRED)
#: Recorded once a human supplied the value.
HUMAN_TRANSCRIBED = "human_transcribed"
#: Recorded when a human changes any stored value.
HUMAN_CORRECTED = "human_corrected"


def _clean(value: Optional[str]) -> str:
    return (value or "").strip()


def apply_corrections(
    fields: list[dict], updated_fields: Mapping[str, str]
) -> list[dict]:
    """Apply officer-typed values to ``fields`` in place.

    Returns one audit correction per field whose stored value changed. A field
    that only had its transcription flag cleared is not a correction: its value
    was still null.
    """
    by_name = {field.get("field"): field for field in fields}
    corrections: list[dict] = []

    for name, raw in updated_fields.items():
        field = by_name.get(name)
        if field is None:
            continue

        value = _clean(raw)
        previous = _clean(field.get("value"))
        if value != previous:
            field["value"] = value or None
            field["verification_status"] = "approved"
            field["validation_status"] = "valid" if value else "missing"
            warnings = list(field.get("warnings") or [])
            if HUMAN_CORRECTED not in warnings:
                warnings.append(HUMAN_CORRECTED)
            field["warnings"] = warnings
            corrections.append(
                {
                    "field": name,
                    "old": previous or None,
                    "new": value or None,
                    "label": field.get("label"),
                }
            )

        if not value:
            continue

        warnings = list(field.get("warnings") or [])
        if any(flag in warnings for flag in STALE_MISSING_WARNINGS):
            field["warnings"] = [w for w in warnings if w not in STALE_MISSING_WARNINGS]
            if any(flag in warnings for flag in TRANSCRIPTION_WARNINGS):
                if HUMAN_TRANSCRIBED not in field["warnings"]:
                    field["warnings"].append(HUMAN_TRANSCRIBED)
            # The value came from a person, not from the rules engine.
            field["extraction_method"] = "manual"
            if field.get("validation_status") in ("unreadable", "missing"):
                field["validation_status"] = "valid"

    return corrections


def missing_required_fields(
    fields: list[dict], required: list[str], labels: Optional[Mapping[str, str]] = None
) -> list[str]:
    """Return the human labels of required fields that are still empty."""
    values = {field.get("field"): _clean(field.get("value")) for field in fields}
    labels = labels or {}
    return [
        labels.get(name, name)
        for name in required
        if not values.get(name)
    ]
