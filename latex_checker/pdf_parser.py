"""PDF parser: extract text lines with template-aware layout detection."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import pdfplumber

from latex_checker.templates import (
    TemplateProfile, UNKNOWN_TEMPLATE, detect_template,
)


@dataclass
class PDFWord:
    """A single word extracted from PDF with position and font metadata."""

    text: str
    x0: float
    x1: float
    top: float
    bottom: float
    fontname: str = ""
    size: float = 0.0


@dataclass
class PDFLine:
    """A visual text line in the PDF (within a single column)."""

    page: int           # 1-indexed
    line_on_page: int   # 1-indexed line number within the page
    text: str
    x0: float           # left edge of leftmost word
    x1: float           # right edge of rightmost word
    top: float
    bottom: float
    words: list[PDFWord] = field(default_factory=list)

    @property
    def width(self) -> float:
        return self.x1 - self.x0


def _percentile_margin(lines: list, pct: float = 0.85) -> float:
    """Compute right margin as the pct-th percentile of line x1 values.

    Rounds to nearest 3pt. This avoids being skewed by short
    paragraph-ending lines (which pull the mode too low).
    """
    x1s = sorted(l.x1 for l in lines)
    idx = int(len(x1s) * pct)
    idx = min(idx, len(x1s) - 1)
    return round(x1s[idx] / 3) * 3


@dataclass
class PDFPage:
    """Metadata for a single PDF page."""

    number: int         # 1-indexed
    width: float
    height: float
    is_two_column: bool = False
    column_boundary: float = 0.0  # x-coordinate separating columns
    lines: list[PDFLine] = field(default_factory=list)

    def get_right_margin_for_line(self, line: "PDFLine") -> float:
        """Get the expected right margin for a specific line, column-aware.

        Uses the 85th percentile of x1 values to avoid being skewed by
        short paragraph-ending lines.
        """
        if self.is_two_column:
            if (line.x0 + line.x1) / 2 < self.column_boundary:
                col_lines = [l for l in self.lines
                             if (l.x0 + l.x1) / 2 < self.column_boundary
                             and len(l.text) > 20]
            else:
                col_lines = [l for l in self.lines
                             if (l.x0 + l.x1) / 2 >= self.column_boundary
                             and len(l.text) > 20]
            if col_lines:
                return _percentile_margin(col_lines)
        return self._global_right_margin

    @property
    def _global_right_margin(self) -> float:
        if not self.lines:
            return self.width - 72.0
        long_lines = [l for l in self.lines if len(l.text) > 20]
        if not long_lines:
            return max(l.x1 for l in self.lines)
        return _percentile_margin(long_lines)

    @property
    def text_left_margin(self) -> float:
        if not self.lines:
            return 72.0
        x0s = [l.x0 for l in self.lines if len(l.text) > 20]
        if not x0s:
            return self.lines[0].x0
        rounded = [round(x / 5) * 5 for x in x0s]
        return min(set(rounded), key=lambda v: -rounded.count(v))

    @property
    def text_right_margin(self) -> float:
        return self._global_right_margin


@dataclass
class ParsedPDF:
    """A fully parsed PDF with pages, lines, and layout info."""

    path: str
    pages: list[PDFPage]
    template: TemplateProfile = field(default_factory=lambda: UNKNOWN_TEMPLATE)

    @property
    def all_lines(self) -> list[PDFLine]:
        result = []
        for page in self.pages:
            result.extend(page.lines)
        return result

    @property
    def total_pages(self) -> int:
        return len(self.pages)


def _is_line_number(w: dict, template: TemplateProfile) -> bool:
    """Check if a word looks like a margin line number."""
    if not (w["text"].strip().isdigit() and len(w["text"].strip()) <= 3):
        return False
    # Left-side line numbers
    if template.line_number_max_x > 0 and w["x0"] < template.line_number_max_x:
        return True
    # Right-side line numbers (ACL format has line numbers on both margins)
    if template.line_number_min_x_right > 0 and w["x0"] > template.line_number_min_x_right:
        return True
    return False


def _filter_line_numbers(words: list[dict], template: TemplateProfile) -> list[dict]:
    """Remove line number words based on template profile."""
    if not template.has_line_numbers:
        return words
    return [w for w in words if not _is_line_number(w, template)]


def _detect_columns(words: list[dict], page_width: float,
                    template: TemplateProfile) -> tuple[bool, float]:
    """Detect if the page has a two-column layout.

    Returns (is_two_column, column_boundary_x).

    If the template declares two-column layout, uses the template's
    column boundary. Otherwise falls back to gap-based auto-detection.
    """
    # If template declares column layout, use it directly
    if template.name != "Unknown" and template.is_two_column:
        boundary = page_width * template.column_boundary_frac
        return True, boundary

    if template.name != "Unknown" and not template.is_two_column:
        return False, 0.0

    # --- Auto-detection fallback for unknown templates ---
    if len(words) < 20:
        return False, 0.0

    # Filter out line numbers and wide words (figures/tables)
    body_words = [w for w in words
                  if (w["x1"] - w["x0"]) < page_width * 0.35
                  and not (w["text"].strip().isdigit()
                           and len(w["text"].strip()) <= 3
                           and (w["x0"] < 40.0
                                or w["x0"] > page_width * 0.93))]
    if len(body_words) < 15:
        return False, 0.0

    centers = sorted((w["x0"] + w["x1"]) / 2 for w in body_words)

    search_left = page_width * 0.30
    search_right = page_width * 0.70

    best_gap = 0.0
    best_boundary = 0.0
    for i in range(len(centers) - 1):
        mid = (centers[i] + centers[i + 1]) / 2
        if search_left <= mid <= search_right:
            gap = centers[i + 1] - centers[i]
            if gap > best_gap:
                best_gap = gap
                best_boundary = mid

    if best_gap >= 10.0:
        return True, best_boundary

    return False, 0.0


def _split_words_by_column(words: list[dict], boundary: float) -> tuple[list[dict], list[dict]]:
    """Split words into left and right columns based on boundary."""
    left = [w for w in words if (w["x0"] + w["x1"]) / 2 < boundary]
    right = [w for w in words if (w["x0"] + w["x1"]) / 2 >= boundary]
    return left, right


def _group_words_to_lines(words: list[dict], page_num: int,
                          line_start: int = 1) -> tuple[list[PDFLine], int]:
    """Group words into visual lines by y-coordinate. Returns (lines, next_line_idx)."""
    if not words:
        return [], line_start

    # Group by y-coordinate
    line_groups: dict[float, list[dict]] = {}
    for w in words:
        y_key = round(w["top"], 1)
        merged = False
        for existing_y in list(line_groups.keys()):
            if abs(y_key - existing_y) < 2.0:
                line_groups[existing_y].append(w)
                merged = True
                break
        if not merged:
            line_groups[y_key] = [w]

    lines: list[PDFLine] = []
    idx = line_start
    for y_key, group in sorted(line_groups.items()):
        group.sort(key=lambda w: w["x0"])
        pdf_words = [
            PDFWord(
                text=w["text"],
                x0=w["x0"], x1=w["x1"],
                top=w["top"], bottom=w["bottom"],
                fontname=w.get("fontname", ""),
                size=w.get("size", 0.0),
            )
            for w in group
        ]
        line_text = " ".join(w.text for w in pdf_words)
        pdf_line = PDFLine(
            page=page_num,
            line_on_page=idx,
            text=line_text,
            x0=min(w.x0 for w in pdf_words),
            x1=max(w.x1 for w in pdf_words),
            top=min(w.top for w in pdf_words),
            bottom=max(w.bottom for w in pdf_words),
            words=pdf_words,
        )
        lines.append(pdf_line)
        idx += 1

    return lines, idx


class PDFParser:
    """Extract structured text from PDF files with template-aware parsing."""

    def parse(self, filepath: str | Path) -> ParsedPDF:
        filepath = Path(filepath)
        pdf = pdfplumber.open(str(filepath))

        template = detect_template(pdf)

        pages: list[PDFPage] = []

        for page_num, page in enumerate(pdf.pages, start=1):
            raw_words = page.extract_words(
                keep_blank_chars=True,
                extra_attrs=["fontname", "size"],
            )

            # Remove line numbers before any processing
            content_words = _filter_line_numbers(raw_words, template)

            is_two_col, boundary = _detect_columns(
                content_words, page.width, template)

            pdf_page = PDFPage(
                number=page_num,
                width=page.width,
                height=page.height,
                is_two_column=is_two_col,
                column_boundary=boundary,
            )

            if is_two_col:
                left_words, right_words = _split_words_by_column(
                    content_words, boundary)
                left_lines, next_idx = _group_words_to_lines(
                    left_words, page_num, 1)
                right_lines, _ = _group_words_to_lines(
                    right_words, page_num, next_idx)
                pdf_page.lines = left_lines + right_lines
            else:
                pdf_page.lines, _ = _group_words_to_lines(
                    content_words, page_num, 1)

            pages.append(pdf_page)

        pdf.close()
        return ParsedPDF(path=str(filepath), pages=pages, template=template)
