"""Template detection and profile definitions for academic paper formats.

Supports: ARR (ACL/EMNLP/NAACL), IEEE, ICML, ICLR, NeurIPS.
Detection uses page size, text markers, line numbers, and layout features.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

import pdfplumber


@dataclass
class TemplateProfile:
    """Layout parameters for a specific paper template."""

    name: str
    is_two_column: bool
    has_line_numbers: bool
    # Expected column boundary as fraction of page width (0.5 = center)
    column_boundary_frac: float
    # Expected text margins (pt from page edges)
    left_margin: float
    right_margin: float  # distance from RIGHT edge of page
    # Column gap width (pt) — used to validate column detection
    col_gap: float
    # Line numbers appear left of this x-coordinate (pt); 0 if no line numbers
    line_number_max_x: float
    # Line numbers also appear right of this x-coordinate (pt, from left edge)
    # ACL format has line numbers on both sides; 0 if no right-side line numbers
    line_number_min_x_right: float = 0.0


# Known template profiles
# Page sizes: A4 = 595.28 x 841.89, US Letter = 612 x 792

TEMPLATES: dict[str, TemplateProfile] = {
    "arr": TemplateProfile(
        name="ARR (ACL/EMNLP/NAACL)",
        is_two_column=True,
        has_line_numbers=True,
        column_boundary_frac=0.49,
        left_margin=70.0,
        right_margin=70.0,
        col_gap=25.0,
        line_number_max_x=40.0,
        line_number_min_x_right=555.0,
    ),
    "ieee": TemplateProfile(
        name="IEEE",
        is_two_column=True,
        has_line_numbers=False,
        column_boundary_frac=0.50,
        left_margin=54.0,
        right_margin=54.0,
        col_gap=24.0,
        line_number_max_x=0.0,
    ),
    "icml": TemplateProfile(
        name="ICML",
        is_two_column=True,
        has_line_numbers=False,
        column_boundary_frac=0.50,
        left_margin=54.0,
        right_margin=54.0,
        col_gap=18.0,
        line_number_max_x=0.0,
    ),
    "iclr": TemplateProfile(
        name="ICLR (OpenReview)",
        is_two_column=False,
        has_line_numbers=False,
        column_boundary_frac=0.0,
        left_margin=72.0,
        right_margin=72.0,
        col_gap=0.0,
        line_number_max_x=0.0,
    ),
    "neurips": TemplateProfile(
        name="NeurIPS",
        is_two_column=True,
        has_line_numbers=False,
        column_boundary_frac=0.50,
        left_margin=54.0,
        right_margin=54.0,
        col_gap=18.0,
        line_number_max_x=0.0,
    ),
}

# Fallback for unrecognized templates
UNKNOWN_TEMPLATE = TemplateProfile(
    name="Unknown",
    is_two_column=False,  # will be auto-detected
    has_line_numbers=False,
    column_boundary_frac=0.0,
    left_margin=72.0,
    right_margin=72.0,
    col_gap=0.0,
    line_number_max_x=0.0,
)


def _has_line_numbers(words: list[dict], page_width: float) -> bool:
    """Check if a page has ACL-style line numbers in the left margin."""
    candidates = [
        w for w in words
        if w["x0"] < page_width * 0.08
        and w["text"].strip().isdigit()
        and len(w["text"].strip()) <= 3
    ]
    if len(candidates) < 10:
        return False
    # Should be roughly sequential integers
    nums = sorted(int(w["text"].strip()) for w in candidates)
    sequential = sum(1 for i in range(len(nums) - 1) if nums[i + 1] - nums[i] <= 2)
    return sequential >= len(nums) * 0.6


def _extract_text_markers(pages: list) -> set[str]:
    """Extract template-identifying keywords from first 2 pages."""
    markers: set[str] = set()
    for page in pages[:2]:
        text = (page.extract_text() or "").lower()
        if re.search(r"anonymous\s*acl\s*submission", text):
            markers.add("acl_anon")
        if re.search(r"\bacl\b", text):
            markers.add("acl")
        if re.search(r"\bemnlp\b", text):
            markers.add("emnlp")
        if re.search(r"\bnaacl\b", text):
            markers.add("naacl")
        if re.search(r"\barr\b", text):
            markers.add("arr")
        if re.search(r"\bieee\b", text):
            markers.add("ieee")
        if re.search(r"\bicml\b", text):
            markers.add("icml")
        if re.search(r"international\s+conference\s+on\s+machine\s+learning", text):
            markers.add("icml")
        if re.search(r"\biclr\b", text):
            markers.add("iclr")
        if re.search(r"openreview", text):
            markers.add("iclr")
        if re.search(r"\bneurips\b|\bnips\b", text):
            markers.add("neurips")
    return markers


def detect_template(pdf: pdfplumber.PDF) -> TemplateProfile:
    """Auto-detect the paper template from a pdfplumber PDF object.

    Detection priority:
    1. Text markers (e.g. "Anonymous ACL submission", "IEEE")
    2. Line number presence (strong signal for ARR)
    3. Page size heuristics
    """
    if not pdf.pages:
        return UNKNOWN_TEMPLATE

    markers = _extract_text_markers(pdf.pages)

    # Check line numbers on first body page (skip if only 1 page)
    first_body = pdf.pages[0]
    first_words = first_body.extract_words(keep_blank_chars=True)
    has_linenums = _has_line_numbers(first_words, first_body.width)

    page_width = first_body.width
    page_height = first_body.height
    is_a4 = abs(page_height - 841.89) < 5  # A4
    is_letter = abs(page_height - 792) < 5  # US Letter

    # Text-based detection (highest confidence)
    arr_keywords = {"acl_anon", "acl", "emnlp", "naacl", "arr"}
    if markers & arr_keywords:
        return TEMPLATES["arr"]
    if "ieee" in markers:
        return TEMPLATES["ieee"]
    if "icml" in markers:
        return TEMPLATES["icml"]
    if "iclr" in markers:
        return TEMPLATES["iclr"]
    if "neurips" in markers:
        return TEMPLATES["neurips"]

    # Layout-based detection
    if has_linenums:
        return TEMPLATES["arr"]

    # Page size heuristics
    if is_a4:
        # A4 + two-column is likely ARR/ACL family
        return TEMPLATES["arr"]

    # Fallback: unknown template, will use auto-detection
    return UNKNOWN_TEMPLATE
