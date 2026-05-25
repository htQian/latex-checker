"""Spacing rules (S001-S005)."""

import re

from latex_checker.rules.base import Issue, LineLevelRule, LineInfo, RuleRegistry


@RuleRegistry.register
class S001_DoubleSpace(LineLevelRule):
    rule_id = "S001"
    name = "Double/Multiple Consecutive Spaces"
    severity = "warning"
    category = "spacing"

    _pattern = re.compile(r"(?<=\S)  +(?=\S)")

    def _check_line(self, line: LineInfo, filepath: str) -> list[Issue]:
        if line.in_math:
            return []
        m = self._pattern.search(line.content)
        if m:
            return [Issue(
                rule_id=self.rule_id, severity=self.severity, file=filepath,
                line=line.number, column=m.start() + 1,
                message="Multiple consecutive spaces found.",
                suggestion="Replace with a single space.",
                context=line.content,
            )]
        return []


@RuleRegistry.register
class S002_MissingTildeBeforeCite(LineLevelRule):
    rule_id = "S002"
    name = "Missing ~ Before \\cite"
    severity = "warning"
    category = "spacing"

    _pattern = re.compile(r"[a-zA-Z0-9)]\s\\cite[pt]?\{")

    def _check_line(self, line: LineInfo, filepath: str) -> list[Issue]:
        if self._pattern.search(line.content):
            return [Issue(
                rule_id=self.rule_id, severity=self.severity, file=filepath,
                line=line.number, column=0,
                message="Regular space before \\cite (should be non-breaking ~).",
                suggestion="Replace the space with ~: word~\\cite{...}.",
                context=line.content,
            )]
        return []


@RuleRegistry.register
class S003_MissingTildeBeforeRef(LineLevelRule):
    rule_id = "S003"
    name = "Missing ~ Before \\ref"
    severity = "warning"
    category = "spacing"

    _pattern = re.compile(
        r"(Figure|Table|Section|Equation|Fig\.|Tab\.|Sec\.|Eq\.)\s"
        r"\\(ref|eqref|autoref|cref)\{"
    )

    def _check_line(self, line: LineInfo, filepath: str) -> list[Issue]:
        if self._pattern.search(line.content):
            return [Issue(
                rule_id=self.rule_id, severity=self.severity, file=filepath,
                line=line.number, column=0,
                message="Regular space before \\ref (should be non-breaking ~).",
                suggestion="Replace with ~: Figure~\\ref{...}.",
                context=line.content,
            )]
        return []


@RuleRegistry.register
class S004_TrailingWhitespace(LineLevelRule):
    rule_id = "S004"
    name = "Trailing Whitespace"
    severity = "info"
    category = "spacing"

    _pattern = re.compile(r"[ \t]+$")

    def _check_line(self, line: LineInfo, filepath: str) -> list[Issue]:
        if self._pattern.search(line.content):
            return [Issue(
                rule_id=self.rule_id, severity=self.severity, file=filepath,
                line=line.number, column=len(line.content.rstrip()) + 1,
                message="Trailing whitespace at end of line.",
                suggestion="Remove trailing spaces/tabs.",
                context=line.content,
            )]
        return []


@RuleRegistry.register
class S005_TabCharacter(LineLevelRule):
    rule_id = "S005"
    name = "Tab Character"
    severity = "info"
    category = "spacing"

    def _check_line(self, line: LineInfo, filepath: str) -> list[Issue]:
        if "\t" in line.content:
            return [Issue(
                rule_id=self.rule_id, severity=self.severity, file=filepath,
                line=line.number, column=line.content.index("\t") + 1,
                message="Tab character found (consider using spaces).",
                suggestion="Replace tabs with spaces for consistent indentation.",
                context=line.content,
            )]
        return []
