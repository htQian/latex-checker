# LaTeX-Checker

A command-line format checking tool for LaTeX academic papers. Supports both **PDF** and **LaTeX source** (.tex) checking, with automatic template detection for major conference formats.

## Features

- **PDF checking**: Detects formatting issues directly from compiled PDF (spacing, quotes, captions, layout, etc.)
- **LaTeX source checking**: Detects issues in .tex files (punctuation, spacing, references, consistency, typography)
- **Template auto-detection**: Recognizes ARR/ACL, IEEE, ICML, ICLR, NeurIPS templates and adapts checking parameters
- **Dual output**: Generates a **Markdown report** AND an **annotated PDF** with highlighted issues and comments
- **Overleaf support**: Can clone and check directly from Overleaf projects via Git

## Installation

**Requirements**: Python >= 3.10

### From GitHub (recommended)

```bash
pip install git+https://github.com/htQian/latex-checker.git
```

### From source

```bash
git clone https://github.com/htQian/latex-checker.git
cd latex-checker
pip install .
```

After installation, the `latex-checker` command is available globally.

## Usage

### Basic: Check a PDF

```bash
latex-checker -p paper.pdf
```

Output (generated in current directory):
- `report.md` — Markdown report listing all issues with details and suggestions
- `report_annotated.pdf` — Copy of your PDF with color-coded highlights and comment popups

### Check LaTeX source files

```bash
latex-checker -p main.tex
```

### Check an entire project directory

```bash
latex-checker -p ./my-paper/
```

Automatically finds and checks all `.tex` and `.pdf` files in the directory.

### Check both source and PDF together

```bash
latex-checker -p main.tex -p output.pdf
```

### Custom output path

```bash
latex-checker -p paper.pdf -o my_report
# Generates: my_report.md + my_report_annotated.pdf
```

### Filter by severity

```bash
latex-checker -p paper.pdf --severity error      # Only errors
latex-checker -p paper.pdf --severity warning     # Warnings and errors
```

### Disable specific rules

```bash
latex-checker -p paper.pdf --disable-rules PD05 PD08
```

### Check from Overleaf

```bash
export OVERLEAF_TOKEN=your_git_token_here
latex-checker --url https://www.overleaf.com/project/abc123
```

Or pass the token directly:

```bash
latex-checker --url https://www.overleaf.com/project/abc123 --token YOUR_TOKEN
```

### All options

```
Usage: latex-checker [OPTIONS]

Options:
  -p, --path TEXT                 File or directory (.tex/.pdf, repeatable)
  --url TEXT                      Overleaf project URL
  --token TEXT                    Overleaf Git token (or OVERLEAF_TOKEN env)
  -o, --output TEXT               Output basename (default: report)
  --severity [all|error|warning|info]  Minimum severity to report
  --disable-rules TEXT            Rule IDs to disable (e.g. PD05 PD08)
  --help                          Show this message and exit.
```

## Supported Templates

The tool auto-detects paper templates from PDF content and adjusts layout parameters (margins, column detection, line number filtering) accordingly.

| Template | Conferences |
|----------|------------|
| ARR (ACL) | ACL, EMNLP, NAACL, EACL, AACL, Findings |
| IEEE | IEEE conferences and journals |
| ICML | ICML |
| ICLR | ICLR |
| NeurIPS | NeurIPS |

Unknown templates use sensible defaults and still work well for most papers.

## Checking Rules

### PDF Rules (PD01-PD11)

These rules check the compiled PDF output for visual formatting issues.

| Rule | Severity | Description |
|------|----------|-------------|
| PD01 | Warning | Double period (`..`) in text |
| PD02 | Warning | Abnormally large gaps between words (possible double space) |
| PD03 | Warning | TODO / FIXME / XXX remaining in PDF |
| PD04 | Error | Duplicate adjacent words (e.g., "the the") |
| PD05 | Warning | Straight quotes `"..."` instead of curly quotes |
| PD06 | Warning | Hyphen `-` used instead of en-dash `--` in number ranges |
| PD07 | Error | Figure/table caption missing trailing period |
| PD08 | Warning | Very short last line of paragraph (zombie/runt line) |
| PD09 | Warning | Line extends beyond right margin (overfull hbox) |
| PD10 | Info | Possible widow line (isolated line at top of page) |
| PD11 | Info | Possible orphan line (isolated line at bottom of page) |

### LaTeX Source Rules

These rules check `.tex` source files for common mistakes.

| Category | Rules | Examples |
|----------|-------|---------|
| **P** - Punctuation | P001-P008 | Caption missing period, double period, space before comma |
| **S** - Spacing | S001-S005 | Double space, missing `~` before `\cite`/`\ref`, trailing whitespace |
| **L** - Layout | L001-L004 | Zombie lines, lines > 120 chars, multiple blank lines |
| **R** - Reference | R001-R006 | Inconsistent `Fig.`/`Figure`, missing `\label`, hardcoded ref numbers |
| **C** - Consistency | C001-C004 | `e.g.`/`eg` inconsistency, section title case, first person (we/I) |
| **M** - Mistakes | M001-M006 | TODO remnants, repeated words, `\begin`/`\end` mismatch |
| **T** - Typography | T001-T005 | Straight quotes in source, wrong dash type, non-ASCII chars |

## Output Format

### Markdown Report (`report.md`)

```markdown
#### 1. [PD07] **ERROR** - Page 6, Line 55

- **Problem**: Caption does not end with period.
- **Suggestion**: Add '.' at the end of the caption.
- **Context**:
  ​```
  Table 2: Forget Quality of Unlearning Algorithms
  ​```
```

### Annotated PDF (`report_annotated.pdf`)

Issues are highlighted directly on your PDF with color-coded annotations:

| Color | Severity |
|-------|----------|
| Red | Error |
| Yellow | Warning |
| Blue | Info |

Each annotation includes a comment popup with the rule ID, problem description, and fix suggestion. Open the annotated PDF in any PDF reader to browse issues.

## License

MIT
