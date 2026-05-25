"""Layout rules (L001-L004)."""

import re

from latex_checker.rules.base import (
    Issue, LineLevelRule, FileLevelRule, LineInfo, ParsedFile, RuleRegistry,
)


@RuleRegistry.register
class L001_ZombieLine(FileLevelRule):
    rule_id = "L001"
    name = "Zombie Line (1-2 words)"
    severity = "warning"
    category = "layout"

    _cmd_re = re.compile(r"^\\[a-zA-Z]")

    def check(self, parsed_file: ParsedFile) -> list[Issue]:
        issues = []
        lines = parsed_file.lines
        for i, li in enumerate(lines):
            if li.in_comment or li.in_verbatim or li.in_math:
                continue
            if li.number <= parsed_file.preamble_end:
                continue
            s = li.stripped
            if not s or self._cmd_re.match(s):
                continue
            # Remove inline LaTeX commands for word counting
            text = re.sub(r"\\[a-zA-Z]+(\{[^}]*\})?", "", s)
            text = re.sub(r"[{}~$%]", " ", text).strip()
            words = text.split()
            if len(words) <= 2 and len(words) >= 1:
                # Check previous line is not blank (meaning this continues a paragraph)
                if i > 0 and lines[i - 1].stripped:
                    issues.append(Issue(
                        rule_id=self.rule_id, severity=self.severity,
                        file=parsed_file.path, line=li.number, column=0,
                        message=f"Zombie line: only {len(words)} word(s).",
                        suggestion="Merge with the previous line or rewrite.",
                        context=li.content,
                    ))
        return issues


@RuleRegistry.register
class L002_LongLine(LineLevelRule):
    rule_id = "L002"
    name = "Long Source Line"
    severity = "info"
    category = "layout"

    MAX_LEN = 120

    def _check_line(self, line: LineInfo, filepath: str) -> list[Issue]:
        if len(line.content) > self.MAX_LEN:
            # Skip lines that are mostly URLs or file paths
            if re.search(r"\\(url|href|includegraphics)\{", line.content):
                return []
            return [Issue(
                rule_id=self.rule_id, severity=self.severity, file=filepath,
                line=line.number, column=self.MAX_LEN + 1,
                message=f"Line is {len(line.content)} characters (>{self.MAX_LEN}).",
                suggestion="Break the line at a natural point for readability.",
                context=line.content,
            )]
        return []


@RuleRegistry.register
class L003_MultipleBlankLines(FileLevelRule):
    rule_id = "L003"
    name = "Multiple Consecutive Blank Lines"
    severity = "info"
    category = "layout"

    def check(self, parsed_file: ParsedFile) -> list[Issue]:
        issues = []
        blank_count = 0
        for li in parsed_file.lines:
            if not li.stripped:
                blank_count += 1
                if blank_count == 3:
                    issues.append(Issue(
                        rule_id=self.rule_id, severity=self.severity,
                        file=parsed_file.path, line=li.number, column=0,
                        message="3+ consecutive blank lines.",
                        suggestion="Reduce to 1-2 blank lines.",
                        context="",
                    ))
            else:
                blank_count = 0
        return issues


@RuleRegistry.register
class L004_ParagraphStartsLowercase(FileLevelRule):
    rule_id = "L004"
    name = "Paragraph Starts with Lowercase"
    severity = "warning"
    category = "layout"

    def check(self, parsed_file: ParsedFile) -> list[Issue]:
        issues = []
        prev_blank = False
        for li in parsed_file.lines:
            if li.number <= parsed_file.preamble_end:
                prev_blank = not li.stripped
                continue
            if li.in_comment or li.in_verbatim or li.in_math:
                prev_blank = not li.stripped
                continue

            if prev_blank and li.stripped:
                first_text = re.sub(r"^\\[a-zA-Z]+\s*", "", li.stripped)
                if first_text and first_text[0].islower():
                    issues.append(Issue(
                        rule_id=self.rule_id, severity=self.severity,
                        file=parsed_file.path, line=li.number, column=0,
                        message="Paragraph appears to start with lowercase.",
                        suggestion="Capitalize or remove the accidental blank line above.",
                        context=li.content,
                    ))

            prev_blank = not li.stripped
        return issues
