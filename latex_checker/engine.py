"""Rule engine: Issue model, Rule base classes, registry, and execution."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class Issue:
    """A single formatting issue found in a LaTeX file."""

    rule_id: str        # e.g. "P001"
    severity: str       # "error" | "warning" | "info"
    file: str           # e.g. "main.tex"
    line: int           # 1-indexed line number
    column: int         # 1-indexed column, 0 if not applicable
    message: str        # Human-readable description
    suggestion: str     # How to fix it
    context: str        # The source line content


@dataclass
class LineInfo:
    """Parsed information for a single source line."""

    number: int
    content: str
    stripped: str
    in_math: bool = False
    in_verbatim: bool = False
    in_comment: bool = False
    env_stack: list[str] = field(default_factory=list)


@dataclass
class ParsedFile:
    """A fully parsed LaTeX file with line info and context."""

    path: str
    lines: list[LineInfo]
    preamble_end: int = 0  # line number of \begin{document}


class Rule(ABC):
    """Base class for all lint rules."""

    rule_id: str = ""
    name: str = ""
    severity: str = "warning"
    category: str = ""

    @abstractmethod
    def check(self, parsed_file: ParsedFile) -> list[Issue]:
        ...


class LineLevelRule(Rule):
    """Rule that checks each line independently."""

    def check(self, parsed_file: ParsedFile) -> list[Issue]:
        issues = []
        for line_info in parsed_file.lines:
            if line_info.in_comment or line_info.in_verbatim:
                continue
            if line_info.number <= parsed_file.preamble_end:
                continue
            issues.extend(self._check_line(line_info, parsed_file.path))
        return issues

    @abstractmethod
    def _check_line(self, line: LineInfo, filepath: str) -> list[Issue]:
        ...


class FileLevelRule(Rule):
    """Rule that analyzes the whole file for consistency patterns."""

    @abstractmethod
    def check(self, parsed_file: ParsedFile) -> list[Issue]:
        ...


class ProjectLevelRule(Rule):
    """Rule that analyzes ALL files together for cross-file consistency."""

    def check(self, parsed_file: ParsedFile) -> list[Issue]:
        # Not used — the engine calls check_project() instead.
        return []

    @abstractmethod
    def check_project(self, parsed_files: list[ParsedFile]) -> list[Issue]:
        ...


class RuleRegistry:
    """Global registry of all available rules."""

    _rules: dict[str, Rule] = {}

    @classmethod
    def register(cls, rule_class: type[Rule]):
        """Decorator to auto-register a rule class."""
        instance = rule_class()
        cls._rules[instance.rule_id] = instance
        return rule_class

    @classmethod
    def get_all_rules(cls) -> list[Rule]:
        return list(cls._rules.values())

    @classmethod
    def get_active_rules(cls, disabled_rules: set[str] | None = None,
                         min_severity: str = "info") -> list[Rule]:
        severity_order = {"error": 0, "warning": 1, "info": 2}
        min_level = severity_order.get(min_severity, 2)
        disabled = disabled_rules or set()
        return [
            r for r in cls._rules.values()
            if r.rule_id not in disabled
            and severity_order.get(r.severity, 2) <= min_level
        ]


class LintEngine:
    """Execute rules against parsed files and collect issues."""

    def __init__(self, disabled_rules: set[str] | None = None,
                 min_severity: str = "info"):
        self.rules = RuleRegistry.get_active_rules(disabled_rules, min_severity)

    def run(self, files: list[ParsedFile]) -> list[Issue]:
        all_issues = []
        per_file_rules = [r for r in self.rules if not isinstance(r, ProjectLevelRule)]
        project_rules = [r for r in self.rules if isinstance(r, ProjectLevelRule)]

        # Per-file rules (Line + File level)
        for pf in files:
            for rule in per_file_rules:
                all_issues.extend(rule.check(pf))

        # Project-wide rules (cross-file consistency)
        for rule in project_rules:
            all_issues.extend(rule.check_project(files))

        all_issues.sort(key=lambda i: (i.file, i.line, i.column))
        return all_issues
