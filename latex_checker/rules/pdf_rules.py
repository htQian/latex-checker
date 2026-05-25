"""PDF-specific formatting rules (PD01-PD11).

These rules operate on extracted PDF text and layout, catching issues
that are only visible in the compiled output.
"""

from __future__ import annotations

import re
from abc import ABC, abstractmethod

from latex_checker.engine import Issue
from latex_checker.pdf_parser import ParsedPDF, PDFLine, PDFPage


class PDFRule(ABC):
    """Base class for PDF-level rules."""

    rule_id: str = ""
    name: str = ""
    severity: str = "warning"
    category: str = ""

    @abstractmethod
    def check_pdf(self, pdf: ParsedPDF) -> list[Issue]:
        ...


class PDFLineRule(PDFRule):
    """Rule that checks each PDF text line independently."""

    def check_pdf(self, pdf: ParsedPDF) -> list[Issue]:
        issues = []
        for line in pdf.all_lines:
            issues.extend(self._check_line(line, pdf.path))
        return issues

    @abstractmethod
    def _check_line(self, line: PDFLine, filepath: str) -> list[Issue]:
        ...


class PDFPageRule(PDFRule):
    """Rule that checks layout at the page level."""

    def check_pdf(self, pdf: ParsedPDF) -> list[Issue]:
        issues = []
        for page in pdf.pages:
            issues.extend(self._check_page(page, pdf.path))
        return issues

    @abstractmethod
    def _check_page(self, page: PDFPage, filepath: str) -> list[Issue]:
        ...


# --- Registry for PDF rules ---

class PDFRuleRegistry:
    _rules: dict[str, PDFRule] = {}

    @classmethod
    def register(cls, rule_class: type[PDFRule]):
        instance = rule_class()
        cls._rules[instance.rule_id] = instance
        return rule_class

    @classmethod
    def get_active_rules(cls, disabled_rules: set[str] | None = None,
                         min_severity: str = "info") -> list[PDFRule]:
        severity_order = {"error": 0, "warning": 1, "info": 2}
        min_level = severity_order.get(min_severity, 2)
        disabled = disabled_rules or set()
        return [
            r for r in cls._rules.values()
            if r.rule_id not in disabled
            and severity_order.get(r.severity, 2) <= min_level
        ]


def _loc(line: PDFLine) -> str:
    """Format location as 'Page X, Line Y'."""
    return f"Page {line.page}, Line {line.line_on_page}"


# =========================================================================
# Text-level PDF rules
# =========================================================================

@PDFRuleRegistry.register
class PD01_DoublePeriod(PDFLineRule):
    rule_id = "PD01"
    name = "Double Period in PDF"
    severity = "error"
    category = "punctuation"

    _pattern = re.compile(r"(?<!\.)\.\.(?!\.)")

    def _check_line(self, line: PDFLine, filepath: str) -> list[Issue]:
        m = self._pattern.search(line.text)
        if m:
            return [Issue(
                rule_id=self.rule_id, severity=self.severity, file=filepath,
                line=line.page, column=line.line_on_page,
                message=f"Double period '..' in rendered text. [{_loc(line)}]",
                suggestion="Remove the extra period.",
                context=line.text[:120],
            )]
        return []


@PDFRuleRegistry.register
class PD02_DoubleSpace(PDFLineRule):
    rule_id = "PD02"
    name = "Visible Double Space in PDF"
    severity = "warning"
    category = "spacing"

    # Skip lines that look like math or formulas (single-char words, operators)
    _math_re = re.compile(r"^[A-Za-z=+\-×÷∈∀∃∧∨¬→⇒≤≥().,|]$")

    def _check_line(self, line: PDFLine, filepath: str) -> list[Issue]:
        if len(line.words) < 4:
            return []
        # Skip lines dominated by single-char words (likely math)
        single_char = sum(1 for w in line.words if len(w.text) <= 1)
        if single_char > len(line.words) * 0.4:
            return []
        gaps = []
        for i in range(len(line.words) - 1):
            gap = line.words[i + 1].x0 - line.words[i].x1
            if gap > 0:
                gaps.append((i, gap))
        if not gaps:
            return []
        avg_gap = sum(g for _, g in gaps) / len(gaps)
        if avg_gap <= 0:
            return []
        for idx, gap in gaps:
            # Tighter thresholds: 3.5x average AND at least 8pt absolute
            if gap > avg_gap * 3.5 and gap > 8.0:
                w1 = line.words[idx].text
                w2 = line.words[idx + 1].text
                return [Issue(
                    rule_id=self.rule_id, severity=self.severity, file=filepath,
                    line=line.page, column=line.line_on_page,
                    message=f"Abnormally large gap between '{w1}' and '{w2}'. [{_loc(line)}]",
                    suggestion="Check for double spaces in source.",
                    context=line.text[:120],
                )]
        return []


@PDFRuleRegistry.register
class PD03_TodoInPDF(PDFLineRule):
    rule_id = "PD03"
    name = "TODO/FIXME in Compiled PDF"
    severity = "error"
    category = "common"

    _pattern = re.compile(r"\b(TODO|FIXME|HACK|XXX|TBD)\b|\?\?\?", re.IGNORECASE)

    def _check_line(self, line: PDFLine, filepath: str) -> list[Issue]:
        m = self._pattern.search(line.text)
        if m:
            return [Issue(
                rule_id=self.rule_id, severity=self.severity, file=filepath,
                line=line.page, column=line.line_on_page,
                message=f"'{m.group(0)}' appears in compiled PDF! [{_loc(line)}]",
                suggestion="Remove all debug markers before submission.",
                context=line.text[:120],
            )]
        return []


@PDFRuleRegistry.register
class PD04_DuplicateWord(PDFLineRule):
    rule_id = "PD04"
    name = "Duplicate Word in PDF"
    severity = "error"
    category = "common"

    _pattern = re.compile(r"\b(\w{2,})\s+\1\b", re.IGNORECASE)
    _allowed = {"had", "that", "can", "do"}

    def _check_line(self, line: PDFLine, filepath: str) -> list[Issue]:
        m = self._pattern.search(line.text)
        if m and m.group(1).lower() not in self._allowed:
            # Skip pure-number duplicates in table-like lines
            if m.group(1).isdigit():
                return []
            return [Issue(
                rule_id=self.rule_id, severity=self.severity, file=filepath,
                line=line.page, column=line.line_on_page,
                message=f"Duplicate word '{m.group(1)}' in PDF. [{_loc(line)}]",
                suggestion="Remove one instance.",
                context=line.text[:120],
            )]
        return []


@PDFRuleRegistry.register
class PD05_StraightQuotes(PDFLineRule):
    rule_id = "PD05"
    name = "Straight Quotes in PDF"
    severity = "warning"
    category = "typography"

    # In properly compiled LaTeX, quotes should be curly (Unicode " " ' ')
    # Straight quotes " in PDF text indicate source used "..." instead of ``...''
    _pattern = re.compile(r'"')

    def _check_line(self, line: PDFLine, filepath: str) -> list[Issue]:
        if self._pattern.search(line.text):
            return [Issue(
                rule_id=self.rule_id, severity=self.severity, file=filepath,
                line=line.page, column=line.line_on_page,
                message=f"Straight quote character found in PDF. [{_loc(line)}]",
                suggestion="Use ``...'' in LaTeX source for proper curly quotes.",
                context=line.text[:120],
            )]
        return []


@PDFRuleRegistry.register
class PD06_HyphenInRange(PDFLineRule):
    rule_id = "PD06"
    name = "Hyphen in Number Range"
    severity = "warning"
    category = "typography"

    # In PDF, en-dash is \u2013, em-dash is \u2014, hyphen is -
    # Match "digit - digit" that looks like a range (e.g., "1-10", "2024-2025")
    # Exclude version strings like "3.1-8B", "v2-final", model names
    _pattern = re.compile(r"(?<![.\w])\d+\s*-\s*\d+(?![A-Za-z])")
    _endash = re.compile(r"\d\s*\u2013\s*\d")

    def _check_line(self, line: PDFLine, filepath: str) -> list[Issue]:
        if self._pattern.search(line.text) and not self._endash.search(line.text):
            return [Issue(
                rule_id=self.rule_id, severity=self.severity, file=filepath,
                line=line.page, column=line.line_on_page,
                message=f"Hyphen used in number range (should be en-dash). [{_loc(line)}]",
                suggestion="Use -- in source for en-dash in ranges.",
                context=line.text[:120],
            )]
        return []


@PDFRuleRegistry.register
class PD07_CaptionMissingPeriod(PDFPageRule):
    rule_id = "PD07"
    name = "Caption Missing Period in PDF"
    severity = "error"
    category = "punctuation"

    _caption_start = re.compile(
        r"^(Figure|Fig\.|Table|Tab\.)\s+\d+[.:]\s", re.IGNORECASE
    )

    def _check_page(self, page: PDFPage, filepath: str) -> list[Issue]:
        issues = []
        lines = page.lines
        for i, line in enumerate(lines):
            if not self._caption_start.match(line.text):
                continue
            # Found caption start — trace continuation lines to find the end.
            # Caption text typically wraps 1-6 lines before the figure/table body.
            caption_start = line
            last_line = line
            max_cont = 8  # captions rarely exceed this many lines
            for j in range(i + 1, min(i + 1 + max_cont, len(lines))):
                # If the current last_line already ends with punctuation,
                # the caption is complete — stop before consuming table data
                if last_line.text.rstrip() and last_line.text.rstrip()[-1] in ".!?":
                    break
                nxt = lines[j]
                if self._caption_start.match(nxt.text):
                    break
                if abs(nxt.x0 - line.x0) > 40:
                    break
                if nxt.top - last_line.bottom > (last_line.bottom - last_line.top) * 2:
                    break
                last_line = nxt
            # Check if the last line of the caption ends with punctuation
            end_text = last_line.text.rstrip()
            if end_text and end_text[-1] not in ".!?":
                issues.append(Issue(
                    rule_id=self.rule_id, severity=self.severity, file=filepath,
                    line=caption_start.page, column=caption_start.line_on_page,
                    message=f"Caption does not end with period. "
                            f"[Page {page.number}, starts Line {caption_start.line_on_page}, "
                            f"ends Line {last_line.line_on_page}]",
                    suggestion="Add '.' at the end of the caption.",
                    context=last_line.text[:120],
                ))
        return issues


# =========================================================================
# Layout-level PDF rules (position-based)
# =========================================================================

@PDFRuleRegistry.register
class PD08_ZombieLineInPDF(PDFPageRule):
    rule_id = "PD08"
    name = "Short Orphan Line in PDF"
    severity = "warning"
    category = "layout"

    def _check_page(self, page: PDFPage, filepath: str) -> list[Issue]:
        issues = []
        lines = page.lines
        for i, line in enumerate(lines):
            if len(line.text.strip()) < 5:
                continue
            right_margin = page.get_right_margin_for_line(line)
            left_margin = page.text_left_margin
            text_area_width = right_margin - left_margin
            if text_area_width <= 0:
                continue
            line_fill = line.width / text_area_width
            if line_fill < 0.15 and i > 0:
                prev = lines[i - 1]
                # Ensure prev is in same column (similar x0)
                if abs(prev.x0 - line.x0) > 30:
                    continue
                prev_right = page.get_right_margin_for_line(prev)
                prev_area = prev_right - left_margin
                prev_fill = prev.width / prev_area if prev_area > 0 else 0
                if prev_fill > 0.6:
                    word_count = len(line.text.split())
                    if word_count <= 2:
                        issues.append(Issue(
                            rule_id=self.rule_id, severity=self.severity,
                            file=filepath,
                            line=line.page, column=line.line_on_page,
                            message=f"Very short last line of paragraph ({word_count} word(s), "
                                    f"{line_fill:.0%} width). [Page {page.number}, Line {line.line_on_page}]",
                            suggestion="Rewrite to avoid orphan short line, or shorten the previous line.",
                            context=line.text,
                        ))
        return issues


@PDFRuleRegistry.register
class PD09_OverfullLine(PDFPageRule):
    rule_id = "PD09"
    name = "Text Overflowing Margin"
    severity = "warning"
    category = "layout"

    TOLERANCE = 8.0  # pt

    def _check_page(self, page: PDFPage, filepath: str) -> list[Issue]:
        issues = []

        for line in page.lines:
            if len(line.text) <= 20:
                continue
            right_margin = page.get_right_margin_for_line(line)
            threshold = right_margin + self.TOLERANCE
            # Skip lines that span across the column boundary — likely
            # figure/table content that intentionally uses the full width
            if page.is_two_column:
                mid = (line.x0 + line.x1) / 2
                in_left = mid < page.column_boundary
                if in_left and line.x1 > page.column_boundary:
                    continue
            if line.x1 > threshold:
                overflow = line.x1 - right_margin
                issues.append(Issue(
                    rule_id=self.rule_id, severity=self.severity, file=filepath,
                    line=line.page, column=line.line_on_page,
                    message=f"Text overflows right margin by {overflow:.1f}pt. "
                            f"[Page {page.number}, Line {line.line_on_page}]",
                    suggestion="Fix overfull \\hbox: break long words, rephrase, or adjust margins.",
                    context=line.text[:120],
                ))
        return issues


@PDFRuleRegistry.register
class PD10_WidowLine(PDFRule):
    rule_id = "PD10"
    name = "Widow Line"
    severity = "info"
    category = "layout"

    def check_pdf(self, pdf: ParsedPDF) -> list[Issue]:
        """A widow: the last line of a paragraph appears alone at the top of a page."""
        issues = []
        for i, page in enumerate(pdf.pages):
            if not page.lines:
                continue
            first_line = page.lines[0]
            # Check if this is a short line (partial paragraph ending)
            # at the very top, and the previous page exists
            if i == 0:
                continue
            prev_page = pdf.pages[i - 1]
            if not prev_page.lines:
                continue

            text_width = page.text_right_margin - page.text_left_margin
            if text_width <= 0:
                continue
            fill = first_line.width / text_width

            # A widow: short first line (<60% fill) that looks like
            # the end of a paragraph continued from the previous page
            if fill < 0.6 and len(first_line.text.split()) <= 5:
                # Verify previous page's last line was full-width (paragraph continues)
                prev_last = prev_page.lines[-1]
                prev_fill = prev_last.width / text_width if text_width > 0 else 0
                if prev_fill > 0.7:
                    issues.append(Issue(
                        rule_id=self.rule_id, severity=self.severity,
                        file=pdf.path, line=page.number, column=1,
                        message=f"Possible widow line at top of page {page.number}.",
                        suggestion="Add \\widowpenalty=10000 in preamble, or rewrite to avoid.",
                        context=first_line.text[:120],
                    ))
        return issues


@PDFRuleRegistry.register
class PD11_OrphanLine(PDFRule):
    rule_id = "PD11"
    name = "Orphan Line"
    severity = "info"
    category = "layout"

    def check_pdf(self, pdf: ParsedPDF) -> list[Issue]:
        """An orphan: the first line of a paragraph appears alone at the bottom of a page."""
        issues = []
        for i, page in enumerate(pdf.pages):
            if not page.lines or i >= len(pdf.pages) - 1:
                continue
            next_page = pdf.pages[i + 1]
            if not next_page.lines:
                continue

            last_line = page.lines[-1]
            text_width = page.text_right_margin - page.text_left_margin
            if text_width <= 0:
                continue
            fill = last_line.width / text_width

            # An orphan: full-width last line on this page (paragraph start),
            # and the paragraph continues on the next page
            if fill > 0.8:
                next_first = next_page.lines[0]
                # Check if it looks like same paragraph (not a section header etc.)
                next_first_fill = next_first.width / text_width
                # If next page starts with continuation text
                if next_first_fill > 0.7 and len(last_line.text.split()) > 3:
                    # Only flag if this is the ONLY line of this paragraph on this page
                    # (i.e., previous line was blank or short = paragraph break)
                    if len(page.lines) >= 2:
                        prev_line = page.lines[-2]
                        gap = last_line.top - prev_line.bottom
                        # Large gap suggests paragraph break before this line
                        if gap > (last_line.bottom - last_line.top) * 1.5:
                            issues.append(Issue(
                                rule_id=self.rule_id, severity=self.severity,
                                file=pdf.path, line=page.number,
                                column=last_line.line_on_page,
                                message=f"Possible orphan line at bottom of page {page.number}.",
                                suggestion="Add \\clubpenalty=10000 in preamble, or rewrite.",
                                context=last_line.text[:120],
                            ))
        return issues
