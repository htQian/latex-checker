"""Reference and citation rules (R001-R006)."""

import re

from latex_checker.rules.base import (
    Issue, LineLevelRule, FileLevelRule, ProjectLevelRule,
    LineInfo, ParsedFile, RuleRegistry,
)


def _check_ref_consistency_project(parsed_files: list[ParsedFile],
                                   variants: list[str],
                                   entity_name: str, rule_id: str,
                                   severity: str) -> list[Issue]:
    """Check reference style consistency across ALL project files."""
    pattern = re.compile(r"\b(" + "|".join(re.escape(v) for v in variants) + r")\s*[~\\]")
    # Collect all occurrences: {style: [(file, lineno), ...]}
    found: dict[str, list[tuple[str, int]]] = {}
    for pf in parsed_files:
        for li in pf.lines:
            if li.in_comment or li.in_verbatim or li.number <= pf.preamble_end:
                continue
            for m in pattern.finditer(li.content):
                found.setdefault(m.group(1), []).append((pf.path, li.number))

    if len(found) > 1:
        styles = ", ".join(f"'{k}' ({len(v)}x)" for k, v in found.items())
        most_common = max(found, key=lambda k: len(found[k]))
        issues = []
        for style, locations in found.items():
            if style != most_common:
                for filepath, lineno in locations:
                    issues.append(Issue(
                        rule_id=rule_id, severity=severity,
                        file=filepath, line=lineno, column=0,
                        message=f"Inconsistent {entity_name} reference across project: {styles}.",
                        suggestion=f"Use '{most_common}' consistently in all files.",
                        context="",
                    ))
        return issues
    return []


@RuleRegistry.register
class R001_InconsistentFigureRef(ProjectLevelRule):
    rule_id = "R001"
    name = "Inconsistent Figure Reference"
    severity = "warning"
    category = "reference"

    def check_project(self, pfs: list[ParsedFile]) -> list[Issue]:
        return _check_ref_consistency_project(
            pfs, ["Figure", "Fig.", "figure", "fig."],
            "Figure", self.rule_id, self.severity)


@RuleRegistry.register
class R002_InconsistentTableRef(ProjectLevelRule):
    rule_id = "R002"
    name = "Inconsistent Table Reference"
    severity = "warning"
    category = "reference"

    def check_project(self, pfs: list[ParsedFile]) -> list[Issue]:
        return _check_ref_consistency_project(
            pfs, ["Table", "Tab.", "table", "tab."],
            "Table", self.rule_id, self.severity)


@RuleRegistry.register
class R003_InconsistentEquationRef(ProjectLevelRule):
    rule_id = "R003"
    name = "Inconsistent Equation Reference"
    severity = "warning"
    category = "reference"

    def check_project(self, pfs: list[ParsedFile]) -> list[Issue]:
        return _check_ref_consistency_project(
            pfs, ["Equation", "Eq.", "equation", "eq."],
            "Equation", self.rule_id, self.severity)


@RuleRegistry.register
class R004_InconsistentSectionRef(ProjectLevelRule):
    rule_id = "R004"
    name = "Inconsistent Section Reference"
    severity = "warning"
    category = "reference"

    def check_project(self, pfs: list[ParsedFile]) -> list[Issue]:
        return _check_ref_consistency_project(
            pfs, ["Section", "Sec.", "section", "sec."],
            "Section", self.rule_id, self.severity)


@RuleRegistry.register
class R005_MissingLabel(FileLevelRule):
    rule_id = "R005"
    name = "Missing \\label in Float"
    severity = "warning"
    category = "reference"

    _begin_re = re.compile(r"\\begin\{(figure|table|equation|align)\*?\}")
    _end_re = re.compile(r"\\end\{(figure|table|equation|align)\*?\}")
    _label_re = re.compile(r"\\label\{")

    def check(self, parsed_file: ParsedFile) -> list[Issue]:
        issues = []
        in_env: str | None = None
        env_start = 0
        has_label = False

        for li in parsed_file.lines:
            bm = self._begin_re.search(li.content)
            if bm and in_env is None:
                in_env = bm.group(1)
                env_start = li.number
                has_label = False

            if in_env and self._label_re.search(li.content):
                has_label = True

            em = self._end_re.search(li.content)
            if em and in_env:
                if not has_label:
                    issues.append(Issue(
                        rule_id=self.rule_id, severity=self.severity,
                        file=parsed_file.path, line=env_start, column=0,
                        message=f"\\begin{{{in_env}}} without \\label.",
                        suggestion=f"Add \\label{{{in_env[:3]}:xxx}} inside the environment.",
                        context="",
                    ))
                in_env = None
        return issues


@RuleRegistry.register
class R006_HardcodedRefNumber(LineLevelRule):
    rule_id = "R006"
    name = "Hardcoded Reference Number"
    severity = "warning"
    category = "reference"

    _pattern = re.compile(
        r"(Figure|Table|Section|Equation|Fig\.|Tab\.|Sec\.|Eq\.)\s+\d"
    )
    _ref_ok = re.compile(
        r"(Figure|Table|Section|Equation|Fig\.|Tab\.|Sec\.|Eq\.)\s*[~]?\\(ref|eqref|autoref|cref)"
    )

    def _check_line(self, line: LineInfo, filepath: str) -> list[Issue]:
        if line.in_math:
            return []
        if self._pattern.search(line.content) and not self._ref_ok.search(line.content):
            return [Issue(
                rule_id=self.rule_id, severity=self.severity, file=filepath,
                line=line.number, column=0,
                message="Hardcoded reference number (use \\ref instead).",
                suggestion="Replace with \\ref{label} for automatic numbering.",
                context=line.content,
            )]
        return []
