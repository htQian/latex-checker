"""Typography rules (T001-T005)."""

import re

from latex_checker.rules.base import Issue, LineLevelRule, LineInfo, RuleRegistry


@RuleRegistry.register
class T001_StraightQuotes(LineLevelRule):
    rule_id = "T001"
    name = "Straight Quotes"
    severity = "warning"
    category = "typography"

    _pattern = re.compile(r'"([^"]*)"')

    def _check_line(self, line: LineInfo, filepath: str) -> list[Issue]:
        if line.in_math or line.in_verbatim:
            return []
        if re.search(r"\\(url|href|verb|path)\{", line.content):
            return []
        m = self._pattern.search(line.content)
        if m:
            return [Issue(
                rule_id=self.rule_id, severity=self.severity, file=filepath,
                line=line.number, column=m.start() + 1,
                message="Straight double quotes used instead of LaTeX quotes.",
                suggestion="Replace \"text\" with ``text''.",
                context=line.content,
            )]
        return []


@RuleRegistry.register
class T002_WrongDash(LineLevelRule):
    rule_id = "T002"
    name = "Wrong Dash Usage"
    severity = "warning"
    category = "typography"

    _range_pattern = re.compile(r"\d\s*-\s*\d")
    _em_pattern = re.compile(r"\s+-\s+")

    def _check_line(self, line: LineInfo, filepath: str) -> list[Issue]:
        if line.in_math or line.in_verbatim:
            return []
        issues = []
        if self._range_pattern.search(line.content) and "--" not in line.content:
            m = self._range_pattern.search(line.content)
            issues.append(Issue(
                rule_id=self.rule_id, severity=self.severity, file=filepath,
                line=line.number, column=m.start() + 1 if m else 0,
                message="Hyphen used in number range (should be en-dash --).",
                suggestion="Use '--' for ranges: e.g., 1--10.",
                context=line.content,
            ))
        if self._em_pattern.search(line.content) and "---" not in line.content:
            m = self._em_pattern.search(line.content)
            if m and "--" not in line.content:
                issues.append(Issue(
                    rule_id=self.rule_id, severity=self.severity, file=filepath,
                    line=line.number, column=m.start() + 1,
                    message="Spaced hyphen (should be em-dash ---).",
                    suggestion="Use '---' for parenthetical dashes.",
                    context=line.content,
                ))
        return issues


@RuleRegistry.register
class T003_NonAscii(LineLevelRule):
    rule_id = "T003"
    name = "Non-ASCII Character"
    severity = "info"
    category = "typography"

    _pattern = re.compile(r"[^\x00-\x7F]")

    def _check_line(self, line: LineInfo, filepath: str) -> list[Issue]:
        if line.in_verbatim:
            return []
        m = self._pattern.search(line.content)
        if m:
            ch = m.group(0)
            return [Issue(
                rule_id=self.rule_id, severity=self.severity, file=filepath,
                line=line.number, column=m.start() + 1,
                message=f"Non-ASCII character '{ch}' (U+{ord(ch):04X}).",
                suggestion="Use LaTeX command for accented characters, or ensure xelatex/lualatex.",
                context=line.content,
            )]
        return []


@RuleRegistry.register
class T004_ThreeDots(LineLevelRule):
    rule_id = "T004"
    name = "Three Dots Instead of \\ldots"
    severity = "info"
    category = "typography"

    _pattern = re.compile(r"(?<!\.)\.\.\.(?!\.)")

    def _check_line(self, line: LineInfo, filepath: str) -> list[Issue]:
        if line.in_verbatim:
            return []
        if re.search(r"\\(url|href|path)\{", line.content):
            return []
        m = self._pattern.search(line.content)
        if m:
            return [Issue(
                rule_id=self.rule_id, severity=self.severity, file=filepath,
                line=line.number, column=m.start() + 1,
                message="Three dots '...' used instead of \\ldots.",
                suggestion="Use \\ldots (text) or \\dots (math).",
                context=line.content,
            )]
        return []


@RuleRegistry.register
class T005_MathTextBoundary(LineLevelRule):
    rule_id = "T005"
    name = "Math Variable Not in Math Mode"
    severity = "info"
    category = "typography"

    _pattern = re.compile(r"(?<!\$)\b(variable|parameter|value)\s+([a-z])\b(?!\$)")

    def _check_line(self, line: LineInfo, filepath: str) -> list[Issue]:
        if line.in_math or line.in_verbatim:
            return []
        m = self._pattern.search(line.content)
        if m:
            return [Issue(
                rule_id=self.rule_id, severity=self.severity, file=filepath,
                line=line.number, column=m.start() + 1,
                message=f"Variable '{m.group(2)}' not in math mode.",
                suggestion=f"Use ${m.group(2)}$ in running text.",
                context=line.content,
            )]
        return []
