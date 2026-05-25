"""PDF lint engine: run PDF rules against a parsed PDF."""

from __future__ import annotations

from latex_checker.engine import Issue
from latex_checker.pdf_parser import ParsedPDF
from latex_checker.rules.pdf_rules import PDFRuleRegistry


class PDFLintEngine:
    """Execute PDF rules and collect issues."""

    def __init__(self, disabled_rules: set[str] | None = None,
                 min_severity: str = "info"):
        self.rules = PDFRuleRegistry.get_active_rules(disabled_rules, min_severity)

    def run(self, pdf: ParsedPDF) -> list[Issue]:
        all_issues = []
        for rule in self.rules:
            all_issues.extend(rule.check_pdf(pdf))
        all_issues.sort(key=lambda i: (i.line, i.column))
        return all_issues
