"""Punctuation rules (P001-P008)."""

import re

from latex_checker.rules.base import (
    Issue, LineLevelRule, FileLevelRule, LineInfo, ParsedFile, RuleRegistry,
)


@RuleRegistry.register
class P001_CaptionMissingPeriod(LineLevelRule):
    rule_id = "P001"
    name = "Caption Missing Period"
    severity = "error"
    category = "punctuation"

    _pattern = re.compile(r"\\caption\{([^}]*[^.\s}])\s*\}")

    def _check_line(self, line: LineInfo, filepath: str) -> list[Issue]:
        m = self._pattern.search(line.content)
        if m:
            return [Issue(
                rule_id=self.rule_id, severity=self.severity, file=filepath,
                line=line.number, column=m.start() + 1,
                message="Caption does not end with a period.",
                suggestion="Add '.' before the closing '}' of \\caption.",
                context=line.content,
            )]
        return []


@RuleRegistry.register
class P002_DoublePeriod(LineLevelRule):
    rule_id = "P002"
    name = "Double Period"
    severity = "error"
    category = "punctuation"

    _pattern = re.compile(r"(?<!\.)\.\.(?!\.)")

    def _check_line(self, line: LineInfo, filepath: str) -> list[Issue]:
        if line.in_math:
            return []
        m = self._pattern.search(line.content)
        if m:
            return [Issue(
                rule_id=self.rule_id, severity=self.severity, file=filepath,
                line=line.number, column=m.start() + 1,
                message="Double period '..' found (likely a typo).",
                suggestion="Remove the extra period, or use \\ldots for ellipsis.",
                context=line.content,
            )]
        return []


@RuleRegistry.register
class P003_SpaceBeforePunctuation(LineLevelRule):
    rule_id = "P003"
    name = "Space Before Punctuation"
    severity = "warning"
    category = "punctuation"

    _pattern = re.compile(r"(?<=[a-zA-Z0-9)\"'])\s+([.,;:])")

    def _check_line(self, line: LineInfo, filepath: str) -> list[Issue]:
        if line.in_math:
            return []
        # Skip URL/path lines
        if re.search(r"\\(url|path|href)\{", line.content):
            return []
        m = self._pattern.search(line.content)
        if m:
            return [Issue(
                rule_id=self.rule_id, severity=self.severity, file=filepath,
                line=line.number, column=m.start() + 1,
                message=f"Space before '{m.group(1)}'.",
                suggestion="Remove the space before the punctuation mark.",
                context=line.content,
            )]
        return []


@RuleRegistry.register
class P004_MissingSpaceAfterPunctuation(LineLevelRule):
    rule_id = "P004"
    name = "Missing Space After Punctuation"
    severity = "warning"
    category = "punctuation"

    _pattern = re.compile(r"(?<![\\eg])[.,;:]([a-zA-Z])")
    _exclude = re.compile(r"(e\.g\.|i\.e\.|et al\.|vs\.|etc\.|[a-zA-Z]\.[a-z]{2,4})")

    def _check_line(self, line: LineInfo, filepath: str) -> list[Issue]:
        if line.in_math:
            return []
        if self._exclude.search(line.content):
            return []
        m = self._pattern.search(line.content)
        if m:
            return [Issue(
                rule_id=self.rule_id, severity=self.severity, file=filepath,
                line=line.number, column=m.start() + 1,
                message="Missing space after punctuation mark.",
                suggestion="Add a space after the punctuation mark.",
                context=line.content,
            )]
        return []


@RuleRegistry.register
class P005_EquationMissingPunctuation(LineLevelRule):
    rule_id = "P005"
    name = "Equation Missing Punctuation"
    severity = "warning"
    category = "punctuation"

    _end_pattern = re.compile(r"\\end\{(equation|align|gather|multline)\*?\}")
    _punct_before_end = re.compile(r"[.,;]\s*\\end\{")

    def _check_line(self, line: LineInfo, filepath: str) -> list[Issue]:
        if self._end_pattern.search(line.content):
            if not self._punct_before_end.search(line.content):
                return [Issue(
                    rule_id=self.rule_id, severity=self.severity, file=filepath,
                    line=line.number, column=0,
                    message="Display equation does not end with punctuation.",
                    suggestion="Add '.' or ',' before \\end{...}.",
                    context=line.content,
                )]
        return []


@RuleRegistry.register
class P006_ParenthesisMismatch(FileLevelRule):
    rule_id = "P006"
    name = "Parenthesis/Bracket Mismatch"
    severity = "error"
    category = "punctuation"

    def check(self, parsed_file: ParsedFile) -> list[Issue]:
        issues = []
        stack: list[tuple[str, int]] = []
        pairs = {"(": ")", "[": "]"}
        close_to_open = {")": "(", "]": "["}

        for li in parsed_file.lines:
            if li.in_comment or li.in_verbatim or li.in_math:
                continue
            if li.number <= parsed_file.preamble_end:
                continue
            text = re.sub(r"\\[a-zA-Z]+(\[[^\]]*\])?(\{[^}]*\})?", "", li.content)
            for i, ch in enumerate(text):
                if ch in pairs:
                    stack.append((ch, li.number))
                elif ch in close_to_open:
                    if stack and stack[-1][0] == close_to_open[ch]:
                        stack.pop()
                    else:
                        issues.append(Issue(
                            rule_id=self.rule_id, severity=self.severity,
                            file=parsed_file.path, line=li.number, column=i + 1,
                            message=f"Unmatched closing '{ch}'.",
                            suggestion=f"Add matching opening '{close_to_open[ch]}'.",
                            context=li.content,
                        ))
        for ch, lineno in stack:
            issues.append(Issue(
                rule_id=self.rule_id, severity=self.severity,
                file=parsed_file.path, line=lineno, column=0,
                message=f"Unmatched opening '{ch}'.",
                suggestion=f"Add matching closing '{pairs[ch]}'.",
                context="",
            ))
        return issues


@RuleRegistry.register
class P008_CommaBeforeWhich(LineLevelRule):
    rule_id = "P008"
    name = "Possible Missing Comma Before 'which'"
    severity = "info"
    category = "punctuation"

    _pattern = re.compile(r"[a-z]\s+which\s", re.IGNORECASE)
    _ok_pattern = re.compile(r"(,\s+which|in which|of which|for which|from which|on which)", re.IGNORECASE)

    def _check_line(self, line: LineInfo, filepath: str) -> list[Issue]:
        if line.in_math:
            return []
        if self._pattern.search(line.content) and not self._ok_pattern.search(line.content):
            return [Issue(
                rule_id=self.rule_id, severity=self.severity, file=filepath,
                line=line.number, column=0,
                message="'which' without preceding comma. Consider 'that' or add comma.",
                suggestion="Use 'that' (restrictive, no comma) or ', which' (non-restrictive).",
                context=line.content,
            )]
        return []
