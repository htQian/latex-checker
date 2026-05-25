"""Tests for individual lint rules."""

from pathlib import Path

from latex_checker.parser import LatexParser
from latex_checker.engine import LintEngine, RuleRegistry

# Trigger rule registration
import latex_checker.rules  # noqa: F401

FIXTURE = Path(__file__).parent / "fixtures" / "sample.tex"


def run_on_fixture(rule_ids: set[str] | None = None) -> dict[str, list]:
    """Run all rules on sample.tex and return issues grouped by rule_id."""
    parser = LatexParser()
    pf = parser.parse(FIXTURE)
    engine = LintEngine()
    issues = engine.run([pf])
    by_rule: dict[str, list] = {}
    for issue in issues:
        by_rule.setdefault(issue.rule_id, []).append(issue)
    return by_rule


def test_P001_caption_missing_period():
    by_rule = run_on_fixture()
    assert "P001" in by_rule, "P001 should detect caption without period"


def test_P002_double_period():
    by_rule = run_on_fixture()
    assert "P002" in by_rule, "P002 should detect '..' in text"


def test_S001_double_space():
    by_rule = run_on_fixture()
    assert "S001" in by_rule, "S001 should detect double spaces"


def test_S002_missing_tilde_cite():
    by_rule = run_on_fixture()
    assert "S002" in by_rule, "S002 should detect missing ~ before \\cite"


def test_L001_zombie_line():
    by_rule = run_on_fixture()
    assert "L001" in by_rule, "L001 should detect zombie lines"


def test_M001_todo():
    by_rule = run_on_fixture()
    assert "M001" in by_rule, "M001 should detect TODO/FIXME"


def test_M002_duplicate_word():
    by_rule = run_on_fixture()
    assert "M002" in by_rule, "M002 should detect 'the the'"


def test_T001_straight_quotes():
    by_rule = run_on_fixture()
    assert "T001" in by_rule, "T001 should detect straight quotes"


def test_T002_wrong_dash():
    by_rule = run_on_fixture()
    assert "T002" in by_rule, "T002 should detect wrong dash usage"


def test_C004_first_person():
    by_rule = run_on_fixture()
    assert "C004" in by_rule, "C004 should detect mixed I/we"


if __name__ == "__main__":
    by_rule = run_on_fixture()
    print(f"\nTotal rules triggered: {len(by_rule)}")
    for rule_id, issues in sorted(by_rule.items()):
        print(f"  {rule_id}: {len(issues)} issue(s)")
        for issue in issues[:2]:
            print(f"    L{issue.line}: {issue.message}")
