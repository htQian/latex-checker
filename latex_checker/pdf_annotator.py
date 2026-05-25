"""Annotate a PDF with detected issues using colored highlights and comments."""

from __future__ import annotations

from pathlib import Path

import pymupdf

from latex_checker.engine import Issue
from latex_checker.pdf_parser import PDFParser, ParsedPDF, PDFLine

# Colors: (R, G, B) in 0-1 range
SEVERITY_COLORS = {
    "error":   (1.0, 0.3, 0.3),   # red
    "warning": (1.0, 0.85, 0.3),  # yellow
    "info":    (0.5, 0.7, 1.0),   # blue
}

SEVERITY_STROKE = {
    "error":   (0.8, 0.0, 0.0),
    "warning": (0.7, 0.6, 0.0),
    "info":    (0.2, 0.4, 0.8),
}


def _find_line_for_issue(parsed_pdf: ParsedPDF, issue: Issue) -> PDFLine | None:
    """Find the PDFLine matching an issue's page and line_on_page."""
    page_idx = issue.line - 1  # issue.line is 1-indexed page number
    if page_idx < 0 or page_idx >= len(parsed_pdf.pages):
        return None
    page = parsed_pdf.pages[page_idx]
    for line in page.lines:
        if line.line_on_page == issue.column:  # column stores line_on_page for PDF rules
            return line
    return None


def annotate_pdf(input_path: str | Path, output_path: str | Path,
                 issues: list[Issue], parsed_pdf: ParsedPDF) -> int:
    """Write a copy of the PDF with highlight annotations for each issue.

    Returns the number of annotations added.
    """
    doc = pymupdf.open(str(input_path))
    added = 0

    for issue in issues:
        if not issue.rule_id.startswith("PD"):
            continue

        page_num = issue.line - 1  # 0-indexed for pymupdf
        if page_num < 0 or page_num >= len(doc):
            continue

        page = doc[page_num]
        pdf_line = _find_line_for_issue(parsed_pdf, issue)

        color = SEVERITY_COLORS.get(issue.severity, (1, 1, 0))
        stroke = SEVERITY_STROKE.get(issue.severity, (0.5, 0.5, 0))

        if pdf_line:
            # Draw a highlight rectangle over the line
            rect = pymupdf.Rect(
                pdf_line.x0 - 1,
                pdf_line.top - 1,
                pdf_line.x1 + 1,
                pdf_line.bottom + 1,
            )
            # Add highlight annotation
            highlight = page.add_highlight_annot(rect)
            if highlight:
                highlight.set_colors(stroke=color)
                highlight.set_opacity(0.35)
                highlight.update()

            # Add a small comment icon at the left margin
            icon_rect = pymupdf.Rect(
                max(pdf_line.x0 - 18, 2),
                pdf_line.top,
                max(pdf_line.x0 - 2, 18),
                pdf_line.top + 14,
            )
        else:
            # Fallback: place annotation at top of page
            icon_rect = pymupdf.Rect(10, 10, 26, 24)

        # Add text annotation (comment popup)
        sev = issue.severity.upper()
        comment = f"[{issue.rule_id}] {sev}\n{issue.message}\n\nSuggestion: {issue.suggestion}"
        annot = page.add_text_annot(icon_rect.tl, comment)
        if annot:
            annot.set_colors(stroke=stroke)
            annot.update()

        added += 1

    doc.save(str(output_path))
    doc.close()
    return added
