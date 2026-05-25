"""Report generators (HTML and Markdown) for latex-checker."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from pathlib import Path

import jinja2

from latex_checker.engine import Issue

TEMPLATE_DIR = Path(__file__).parent.parent / "templates"

_SEVERITY_EMOJI = {"error": "X", "warning": "!", "info": "i"}


class HTMLReporter:
    """Generate a self-contained HTML report from a list of issues."""

    def __init__(self, template_dir: str | Path | None = None):
        tdir = Path(template_dir) if template_dir else TEMPLATE_DIR
        self.env = jinja2.Environment(
            loader=jinja2.FileSystemLoader(str(tdir)),
            autoescape=True,
        )

    def generate(self, issues: list[Issue], output_path: str,
                 metadata: dict | None = None):
        template = self.env.get_template("report.html")

        by_file: dict[str, list[Issue]] = defaultdict(list)
        for issue in issues:
            by_file[issue.file].append(issue)

        errors = sum(1 for i in issues if i.severity == "error")
        warnings = sum(1 for i in issues if i.severity == "warning")
        infos = sum(1 for i in issues if i.severity == "info")

        by_category: dict[str, int] = defaultdict(int)
        for issue in issues:
            cat = issue.rule_id[0]  # P, S, L, R, C, M, T
            by_category[cat] += 1

        html = template.render(
            issues_by_file=dict(by_file),
            total=len(issues),
            errors=errors,
            warnings=warnings,
            infos=infos,
            by_category=dict(by_category),
            file_count=len(by_file),
            generated_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            metadata=metadata or {},
        )
        Path(output_path).write_text(html, encoding="utf-8")


class MarkdownReporter:
    """Generate a Markdown report from a list of issues."""

    def generate(self, issues: list[Issue], output_path: str,
                 metadata: dict | None = None):
        by_file: dict[str, list[Issue]] = defaultdict(list)
        for issue in issues:
            by_file[issue.file].append(issue)

        errors = sum(1 for i in issues if i.severity == "error")
        warnings = sum(1 for i in issues if i.severity == "warning")
        infos = sum(1 for i in issues if i.severity == "info")

        lines: list[str] = []
        lines.append("# LaTeX-Checker Report")
        lines.append("")
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        lines.append(f"Generated: {ts}")
        lines.append("")

        # Summary table
        lines.append("## Summary")
        lines.append("")
        lines.append(f"| Severity | Count |")
        lines.append(f"|----------|------:|")
        lines.append(f"| Error    | {errors} |")
        lines.append(f"| Warning  | {warnings} |")
        lines.append(f"| Info     | {infos} |")
        lines.append(f"| **Total** | **{len(issues)}** |")
        lines.append("")

        # Issues grouped by file
        lines.append("## Issues")
        lines.append("")

        for filepath, file_issues in by_file.items():
            fname = Path(filepath).name
            lines.append(f"### {fname}")
            lines.append("")

            for idx, issue in enumerate(file_issues, 1):
                sev_tag = {"error": "**ERROR**", "warning": "WARNING",
                           "info": "info"}.get(issue.severity, issue.severity)
                if issue.rule_id.startswith("PD"):
                    loc = f"Page {issue.line}, Line {issue.column}"
                else:
                    loc = f"Line {issue.line}"
                    if issue.column:
                        loc += f", Col {issue.column}"

                lines.append(f"#### {idx}. [{issue.rule_id}] {sev_tag} - {loc}")
                lines.append("")
                lines.append(f"- **Problem**: {issue.message}")
                lines.append(f"- **Suggestion**: {issue.suggestion}")
                if issue.context and issue.context.strip():
                    ctx = issue.context.strip()
                    lines.append(f"- **Context**:")
                    lines.append(f"  ```")
                    lines.append(f"  {ctx}")
                    lines.append(f"  ```")
                lines.append("")

        md = "\n".join(lines)
        Path(output_path).write_text(md, encoding="utf-8")
