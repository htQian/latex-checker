"""Common mistake rules (M001-M006)."""

import re

from latex_checker.rules.base import (
    Issue, LineLevelRule, FileLevelRule, LineInfo, ParsedFile, RuleRegistry,
)


@RuleRegistry.register
class M001_TodoPlaceholder(FileLevelRule):
    """Check all lines including comments — TODOs are usually in comments."""

    rule_id = "M001"
    name = "TODO/FIXME/Placeholder Text"
    severity = "error"
    category = "common"

    _pattern = re.compile(r"\b(TODO|FIXME|HACK|XXX|TBD)\b|\?\?\?|Lorem ipsum", re.IGNORECASE)

    def check(self, parsed_file: ParsedFile) -> list[Issue]:
        issues = []
        for li in parsed_file.lines:
            if li.number <= parsed_file.preamble_end:
                continue
            m = self._pattern.search(li.content)
            if m:
                issues.append(Issue(
                    rule_id=self.rule_id, severity=self.severity,
                    file=parsed_file.path, line=li.number, column=m.start() + 1,
                    message=f"Placeholder/debug marker '{m.group(0)}' found.",
                    suggestion="Address or remove before submission.",
                    context=li.content,
                ))
        return issues


@RuleRegistry.register
class M002_DuplicateWord(LineLevelRule):
    rule_id = "M002"
    name = "Duplicate Adjacent Words"
    severity = "error"
    category = "common"

    _pattern = re.compile(r"\b(\w+)\s+\1\b", re.IGNORECASE)
    _allowed = {"had", "that", "can", "do"}

    def _check_line(self, line: LineInfo, filepath: str) -> list[Issue]:
        if line.in_math:
            return []
        m = self._pattern.search(line.content)
        if m and m.group(1).lower() not in self._allowed:
            return [Issue(
                rule_id=self.rule_id, severity=self.severity, file=filepath,
                line=line.number, column=m.start() + 1,
                message=f"Duplicate word: '{m.group(1)} {m.group(1)}'.",
                suggestion="Remove one instance.",
                context=line.content,
            )]
        return []


@RuleRegistry.register
class M003_BeginEndMismatch(FileLevelRule):
    rule_id = "M003"
    name = "\\begin/\\end Mismatch"
    severity = "error"
    category = "common"

    _begin_re = re.compile(r"\\begin\{(\w+\*?)\}")
    _end_re = re.compile(r"\\end\{(\w+\*?)\}")

    def check(self, parsed_file: ParsedFile) -> list[Issue]:
        issues = []
        stack: list[tuple[str, int]] = []

        for li in parsed_file.lines:
            if li.in_comment:
                continue
            for m in self._begin_re.finditer(li.content):
                stack.append((m.group(1), li.number))
            for m in self._end_re.finditer(li.content):
                env = m.group(1)
                if stack and stack[-1][0] == env:
                    stack.pop()
                else:
                    issues.append(Issue(
                        rule_id=self.rule_id, severity=self.severity,
                        file=parsed_file.path, line=li.number, column=m.start() + 1,
                        message=f"\\end{{{env}}} without matching \\begin{{{env}}}.",
                        suggestion=f"Add \\begin{{{env}}} or fix the environment name.",
                        context=li.content,
                    ))

        for env, lineno in stack:
            issues.append(Issue(
                rule_id=self.rule_id, severity=self.severity,
                file=parsed_file.path, line=lineno, column=0,
                message=f"\\begin{{{env}}} without matching \\end{{{env}}}.",
                suggestion=f"Add \\end{{{env}}} to close the environment.",
                context="",
            ))
        return issues


@RuleRegistry.register
class M004_LargeCommentBlock(FileLevelRule):
    rule_id = "M004"
    name = "Large Commented-Out Block"
    severity = "info"
    category = "common"

    THRESHOLD = 5

    def check(self, parsed_file: ParsedFile) -> list[Issue]:
        issues = []
        comment_count = 0
        block_start = 0

        for li in parsed_file.lines:
            if li.number <= parsed_file.preamble_end:
                comment_count = 0
                continue
            if li.stripped.startswith("%") and not li.stripped.startswith("%%"):
                if comment_count == 0:
                    block_start = li.number
                comment_count += 1
            else:
                if comment_count >= self.THRESHOLD:
                    issues.append(Issue(
                        rule_id=self.rule_id, severity=self.severity,
                        file=parsed_file.path, line=block_start, column=0,
                        message=f"{comment_count} consecutive commented lines.",
                        suggestion="Remove commented-out content before submission.",
                        context="",
                    ))
                comment_count = 0
        return issues


@RuleRegistry.register
class M005_LowercaseAfterPeriod(LineLevelRule):
    rule_id = "M005"
    name = "Lowercase After Period"
    severity = "warning"
    category = "common"

    _pattern = re.compile(r"\.\s+([a-z])")
    _exclude = re.compile(r"(e\.g\.\s|i\.e\.\s|et al\.\s|vs\.\s|etc\.\s|al\.\s|\.\w+\b)")

    def _check_line(self, line: LineInfo, filepath: str) -> list[Issue]:
        if line.in_math:
            return []
        content = line.content
        if self._exclude.search(content):
            return []
        m = self._pattern.search(content)
        if m:
            return [Issue(
                rule_id=self.rule_id, severity=self.severity, file=filepath,
                line=line.number, column=m.start() + 1,
                message=f"Sentence may start with lowercase '{m.group(1)}'.",
                suggestion="Capitalize the first word after the period.",
                context=line.content,
            )]
        return []


@RuleRegistry.register
class M006_UnescapedSpecialChar(LineLevelRule):
    rule_id = "M006"
    name = "Unescaped Special Character"
    severity = "warning"
    category = "common"

    _pattern = re.compile(r"(?<!\\)([&_#])")

    def _check_line(self, line: LineInfo, filepath: str) -> list[Issue]:
        if line.in_math or line.in_verbatim:
            return []
        # Skip lines that are LaTeX commands
        if re.match(r"\s*\\", line.content):
            return []
        m = self._pattern.search(line.content)
        if m:
            ch = m.group(1)
            return [Issue(
                rule_id=self.rule_id, severity=self.severity, file=filepath,
                line=line.number, column=m.start() + 1,
                message=f"Unescaped special character '{ch}'.",
                suggestion=f"Use '\\{ch}' to escape it.",
                context=line.content,
            )]
        return []
