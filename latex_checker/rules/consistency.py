"""Consistency rules (C001-C004) — all are project-level (cross-file)."""

import re

from latex_checker.rules.base import (
    Issue, ProjectLevelRule, ParsedFile, RuleRegistry,
)


@RuleRegistry.register
class C001_InconsistentAbbreviations(ProjectLevelRule):
    rule_id = "C001"
    name = "Inconsistent Abbreviation Usage"
    severity = "info"
    category = "consistency"

    PAIRS = [
        (re.compile(r"\be\.g\.", re.IGNORECASE), re.compile(r"\beg\b"), "e.g.", "eg"),
        (re.compile(r"\bi\.e\.", re.IGNORECASE), re.compile(r"\bie\b"), "i.e.", "ie"),
        (re.compile(r"\bet al\.\b"), re.compile(r"\bet al\b(?!\.)"), "et al.", "et al"),
    ]

    def check_project(self, parsed_files: list[ParsedFile]) -> list[Issue]:
        issues = []
        for formal_re, informal_re, formal, informal in self.PAIRS:
            formal_locs: list[tuple[str, int]] = []
            informal_locs: list[tuple[str, int]] = []
            for pf in parsed_files:
                for li in pf.lines:
                    if li.in_comment or li.number <= pf.preamble_end:
                        continue
                    if formal_re.search(li.content):
                        formal_locs.append((pf.path, li.number))
                    if informal_re.search(li.content):
                        informal_locs.append((pf.path, li.number))
            if formal_locs and informal_locs:
                for filepath, ln in informal_locs:
                    issues.append(Issue(
                        rule_id=self.rule_id, severity=self.severity,
                        file=filepath, line=ln, column=0,
                        message=f"Mixed '{formal}' and '{informal}' across project.",
                        suggestion=f"Use '{formal}' consistently.",
                        context="",
                    ))
        return issues


@RuleRegistry.register
class C002_InconsistentTitleCase(ProjectLevelRule):
    rule_id = "C002"
    name = "Inconsistent Section Title Capitalization"
    severity = "info"
    category = "consistency"

    _section_re = re.compile(r"\\(section|subsection|subsubsection)\{([^}]+)\}")
    _MINOR_WORDS = {"a", "an", "the", "and", "or", "but", "in", "on", "of",
                     "for", "to", "with", "at", "by", "from", "as", "is", "vs"}

    def _is_title_case(self, title: str) -> bool:
        words = title.split()
        if not words:
            return True
        for i, w in enumerate(words):
            if w.lower() in self._MINOR_WORDS and i != 0:
                continue
            if w and w[0].isupper():
                continue
            return False
        return True

    def check_project(self, parsed_files: list[ParsedFile]) -> list[Issue]:
        titles: list[tuple[str, int, str, bool]] = []  # (file, line, title, is_tc)
        for pf in parsed_files:
            for li in pf.lines:
                m = self._section_re.search(li.content)
                if m:
                    title = m.group(2).strip()
                    titles.append((pf.path, li.number, title,
                                   self._is_title_case(title)))

        if not titles:
            return []
        tc_count = sum(1 for *_, is_tc in titles if is_tc)
        sc_count = len(titles) - tc_count
        if tc_count > 0 and sc_count > 0:
            dominant = "Title Case" if tc_count >= sc_count else "sentence case"
            issues = []
            for filepath, lineno, title, is_tc in titles:
                if (dominant == "Title Case" and not is_tc) or \
                   (dominant == "sentence case" and is_tc):
                    issues.append(Issue(
                        rule_id=self.rule_id, severity=self.severity,
                        file=filepath, line=lineno, column=0,
                        message=f"Section title capitalization inconsistent (dominant: {dominant}).",
                        suggestion=f"Use {dominant} for all section titles.",
                        context=title,
                    ))
            return issues
        return []


@RuleRegistry.register
class C004_FirstPersonInconsistency(ProjectLevelRule):
    rule_id = "C004"
    name = "First Person Inconsistency"
    severity = "info"
    category = "consistency"

    _singular = re.compile(r"\bI\b(?!')")
    _plural = re.compile(r"\b(we|our)\b", re.IGNORECASE)

    def check_project(self, parsed_files: list[ParsedFile]) -> list[Issue]:
        singular_locs: list[tuple[str, int]] = []
        plural_locs: list[tuple[str, int]] = []
        for pf in parsed_files:
            for li in pf.lines:
                if li.in_comment or li.number <= pf.preamble_end:
                    continue
                if self._singular.search(li.content):
                    singular_locs.append((pf.path, li.number))
                if self._plural.search(li.content):
                    plural_locs.append((pf.path, li.number))

        if singular_locs and plural_locs:
            issues = []
            for filepath, ln in singular_locs:
                issues.append(Issue(
                    rule_id=self.rule_id, severity=self.severity,
                    file=filepath, line=ln, column=0,
                    message="Mixed singular 'I' and plural 'we/our' across project.",
                    suggestion="Use 'we' consistently for multi-author papers.",
                    context="",
                ))
            return issues
        return []
