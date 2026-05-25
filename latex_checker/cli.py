"""CLI entry point for latex-checker."""

from __future__ import annotations

import os
from pathlib import Path

import click
from rich.console import Console
from rich.table import Table

from latex_checker.engine import LintEngine
from latex_checker.fetcher import create_fetcher
from latex_checker.parser import LatexParser
from latex_checker.reporter import HTMLReporter, MarkdownReporter

# Trigger rule auto-registration
import latex_checker.rules  # noqa: F401

console = Console()


def _print_summary(issues, label=""):
    errors = sum(1 for i in issues if i.severity == "error")
    warnings = sum(1 for i in issues if i.severity == "warning")
    infos = sum(1 for i in issues if i.severity == "info")
    title = f"{label}Results: {len(issues)} issues" if label else f"Results: {len(issues)} issues"
    table = Table(title=title)
    table.add_column("Severity", style="bold")
    table.add_column("Count", justify="right")
    table.add_row("[red]Error[/red]", str(errors))
    table.add_row("[yellow]Warning[/yellow]", str(warnings))
    table.add_row("[blue]Info[/blue]", str(infos))
    console.print(table)


def _classify_path(p: Path) -> tuple[list[Path], list[Path]]:
    """Classify a path into tex files and pdf files.

    Returns (tex_paths, pdf_paths). For directories, recursively
    collects both .tex and .pdf files.
    """
    tex, pdf = [], []
    if p.is_file():
        if p.suffix.lower() == ".pdf":
            pdf.append(p)
        elif p.suffix.lower() == ".tex":
            tex.append(p)
        else:
            # Try to guess — default to tex
            tex.append(p)
    elif p.is_dir():
        tex.extend(sorted(p.rglob("*.tex")))
        pdf.extend(sorted(p.rglob("*.pdf")))
    return tex, pdf


def _run_tex_check(tex_files: list[Path], disabled: set[str],
                   min_sev: str) -> list:
    """Run LaTeX source checks, return issues."""
    from latex_checker.engine import LintEngine
    from latex_checker.parser import LatexParser

    parser = LatexParser()
    tex_files = parser.resolve_inputs(tex_files)
    console.print(f"  {len(tex_files)} .tex file(s) after resolving includes")
    parsed_files = [parser.parse(f) for f in tex_files]

    engine = LintEngine(disabled_rules=disabled, min_severity=min_sev)
    return engine.run(parsed_files)


def _run_pdf_check(pdf_path: Path, disabled: set[str],
                   min_sev: str) -> tuple[list, "ParsedPDF"]:
    """Run PDF checks on a single file, return (issues, parsed_pdf)."""
    from latex_checker.pdf_parser import PDFParser, ParsedPDF
    from latex_checker.pdf_engine import PDFLintEngine

    console.print(f"  Parsing {pdf_path.name}...")
    parsed_pdf = PDFParser().parse(pdf_path)
    tpl = parsed_pdf.template
    console.print(f"  Template: [cyan]{tpl.name}[/cyan] "
                  f"({'two-column' if tpl.is_two_column else 'single-column'}"
                  f"{', line numbers' if tpl.has_line_numbers else ''})")
    console.print(f"  {parsed_pdf.total_pages} pages, "
                  f"{len(parsed_pdf.all_lines)} text lines")

    engine = PDFLintEngine(disabled_rules=disabled, min_severity=min_sev)
    return engine.run(parsed_pdf), parsed_pdf


@click.command()
@click.option("--url", default=None, help="Overleaf project URL")
@click.option("--path", "-p", multiple=True,
              help="File or directory (.tex/.pdf auto-detected, repeatable)")
@click.option("--token", default=None,
              help="Overleaf Git token (or set OVERLEAF_TOKEN env var)")
@click.option("--output", "-o", default="report",
              help="Output basename (generates .md report + annotated .pdf)")
@click.option("--severity",
              type=click.Choice(["all", "error", "warning", "info"]),
              default="all", help="Minimum severity to report")
@click.option("--disable-rules", multiple=True,
              help="Rule IDs to disable (e.g. T003 PD08)")
def main(url, path, token, output, severity, disable_rules):
    """LaTeX-Checker: Format checking tool for LaTeX academic papers.

    Automatically detects .tex and .pdf files from --path.

    \b
    Examples:
      latex-checker -p paper.pdf
      latex-checker -p main.tex
      latex-checker -p ./my-paper/          # scans all .tex + .pdf
      latex-checker -p main.tex -p paper.pdf
      latex-checker --url https://www.overleaf.com/project/abc123 --token xxx
    """
    token = token or os.getenv("OVERLEAF_TOKEN")
    min_sev = "info" if severity == "all" else severity
    disabled = set(disable_rules)
    all_issues = []

    # Collect files from all --path arguments
    tex_files: list[Path] = []
    pdf_files: list[Path] = []
    for p in path:
        pp = Path(p)
        if not pp.exists():
            console.print(f"[red]Path not found: {p}[/red]")
            return
        t, d = _classify_path(pp)
        tex_files.extend(t)
        pdf_files.extend(d)

    # Overleaf fetch adds to tex_files
    if url:
        fetcher = create_fetcher(url=url, token=token)
        tex_files.extend(fetcher.fetch())

    if not tex_files and not pdf_files:
        console.print("[red]No input provided. Use --path or --url.[/red]")
        console.print("  latex-checker -p ./my-paper/")
        console.print("  latex-checker -p paper.pdf")
        console.print("  latex-checker -p main.tex -p output.pdf")
        return

    # --- LaTeX source checking ---
    if tex_files:
        console.print("[bold]== LaTeX Source Check ==[/bold]")
        tex_issues = _run_tex_check(tex_files, disabled, min_sev)
        all_issues.extend(tex_issues)
        _print_summary(tex_issues, "Source ")

    # --- PDF checking ---
    pdf_parsed_map: dict[Path, object] = {}  # pdf_path -> ParsedPDF
    for pdf_path in pdf_files:
        console.print(f"\n[bold]== PDF Check: {pdf_path.name} ==[/bold]")
        pdf_issues, parsed_pdf = _run_pdf_check(pdf_path, disabled, min_sev)
        all_issues.extend(pdf_issues)
        pdf_parsed_map[pdf_path] = parsed_pdf
        _print_summary(pdf_issues, f"PDF ({pdf_path.name}) ")

    # --- Combined summary ---
    if tex_files and pdf_files:
        console.print("\n[bold]== Combined ==[/bold]")
        _print_summary(all_issues, "Total ")

    if not all_issues:
        console.print("\n[green]No issues found![/green]")
        return

    # Generate outputs: always produce .md + annotated .pdf (if PDF input)
    out_base = Path(output)
    # Strip any extension user might have added
    if out_base.suffix.lower() in (".md", ".pdf", ".html"):
        out_base = out_base.with_suffix("")

    # 1. Markdown report
    md_path = str(out_base) + ".md"
    MarkdownReporter().generate(all_issues, md_path)
    console.print(f"\n[green]Markdown report:[/green] {md_path}")

    # 2. Annotated PDF (one per input PDF)
    if pdf_files:
        from latex_checker.pdf_annotator import annotate_pdf
        for src in pdf_files:
            if len(pdf_files) == 1:
                pdf_out = str(out_base) + "_annotated.pdf"
            else:
                pdf_out = str(out_base) + f"_{src.stem}_annotated.pdf"
            parsed = pdf_parsed_map[src]
            pdf_issues = [i for i in all_issues if i.file == str(src)]
            n = annotate_pdf(src, pdf_out, pdf_issues, parsed)
            console.print(f"[green]Annotated PDF:[/green]  {pdf_out} ({n} annotations)")


if __name__ == "__main__":
    main()
