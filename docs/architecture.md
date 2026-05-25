# LaTeX-Checker Technical Architecture

> Technical design document for the LaTeX-Checker format checking tool.

## 1. System Overview

```
┌──────────────────────────────────────────────────────────────────┐
│                        CLI (click)                                │
│   latex-checker -p paper.pdf -o report                           │
│   latex-checker -p ./my-paper/ -o report                         │
└────────────┬─────────────────────────────────────────────────────┘
             │  auto-detect .tex / .pdf
             ▼
     ┌───────┴────────┐
     │                │
     ▼                ▼
┌──────────┐   ┌──────────────┐
│ .tex     │   │ .pdf         │
│ Pipeline │   │ Pipeline     │
└────┬─────┘   └──────┬───────┘
     │                │
     ▼                ▼
┌──────────┐   ┌──────────────┐
│ Parser   │   │ Template     │
│ +\input  │   │ Detect (ARR/ │
│ resolve  │   │ IEEE/ICML/..)│
└────┬─────┘   └──────┬───────┘
     │                │
     ▼                ▼
┌──────────┐   ┌──────────────┐
│ LintEng  │   │ PDFParser    │
│ (38 src  │   │ (column-aware│
│  rules)  │   │  + filter    │
└────┬─────┘   │  line nums)  │
     │         └──────┬───────┘
     │                │
     │                ▼
     │         ┌──────────────┐
     │         │ PDFLintEng   │
     │         │ (11 PDF      │
     │         │  rules)      │
     │         └──────┬───────┘
     │                │
     └───────┬────────┘
             │ List[Issue]
             ▼
     ┌───────┴────────┐
     │                │
     ▼                ▼
┌──────────┐   ┌──────────────┐
│ Markdown │   │ Annotated    │
│ Report   │   │ PDF          │
│ (.md)    │   │ (PyMuPDF)    │
└──────────┘   └──────────────┘
```

**Pipeline**: `Input → Template Detect → Parser → RuleEngine → Markdown + Annotated PDF`

Each stage is independent and testable. The data flows through as:
1. **CLI** auto-classifies input files by extension (`.tex` vs `.pdf`)
2. **Template Detect** identifies the paper format (ARR/IEEE/ICML/ICLR/NeurIPS) from PDF metadata and layout
3. **Parser** converts `.tex` into `ParsedFile` (with `\input` resolution) or `.pdf` into `ParsedPDF` (column-aware)
4. **RuleEngine** runs rules and produces `List[Issue]`
5. **Reporter** outputs both a Markdown report and an annotated PDF with highlights and comments

---

## 2. Source Fetcher Module (`fetcher.py`)

### 2.1 Overleaf Git Access

Overleaf exposes a Git interface for each project:

```
https://git.overleaf.com/<project-id>
```

Authentication uses username + Overleaf token (generated in Account Settings).

```python
class OverleafFetcher:
    def __init__(self, project_url: str, token: str):
        """
        project_url: Overleaf project URL, e.g.
            https://www.overleaf.com/project/abc123
            or https://git.overleaf.com/abc123
        token: Overleaf Git authentication token
        """

    def fetch(self, dest_dir: str) -> list[Path]:
        """Git clone into dest_dir, return list of .tex file paths."""
        # 1. Extract project ID from URL
        # 2. Construct git URL: https://git.overleaf.com/{project_id}
        # 3. git.Repo.clone_from(git_url, dest_dir,
        #        env={"GIT_ASKPASS": "echo", "GIT_USERNAME": "git",
        #             "GIT_PASSWORD": token})
        # 4. Glob for *.tex files
```

### 2.2 Local Path Access

```python
class LocalFetcher:
    def __init__(self, path: str):
        """path: local directory or single .tex file."""

    def fetch(self) -> list[Path]:
        """Return list of .tex file paths."""
        # If directory: glob *.tex recursively
        # If file: return [path]
```

### 2.3 Unified Interface

```python
def create_fetcher(url: str = None, path: str = None, token: str = None) -> Fetcher:
    if url:
        return OverleafFetcher(url, token)
    elif path:
        return LocalFetcher(path)
    else:
        raise ValueError("Must provide --url or --path")
```

---

## 3. LaTeX Parser Module (`parser.py`)

### 3.1 Parsing Strategy: Hybrid Approach

We use a **two-layer parsing** strategy:

| Layer | Tool | Purpose |
|-------|------|---------|
| Line-level | Raw string + regex | Fast checks: spacing, punctuation, zombie lines |
| AST-level | `pylatexenc` | Structural checks: environments, commands, labels |

**Why hybrid?** Pure regex cannot reliably determine if text is inside math mode, a comment, or a verbatim environment. The AST layer provides this context, while the line-level layer handles the majority of simple pattern checks efficiently.

### 3.2 Data Model

```python
@dataclass
class LineInfo:
    number: int          # 1-indexed line number
    content: str         # raw line content
    stripped: str        # content with leading/trailing whitespace removed
    in_math: bool        # inside $...$, \[...\], equation, align, etc.
    in_verbatim: bool    # inside verbatim, lstlisting, minted, etc.
    in_comment: bool     # line starts with % (after stripping)
    env_stack: list[str] # current environment nesting, e.g. ["document", "figure"]

@dataclass
class ParsedFile:
    path: str
    lines: list[LineInfo]
    ast: LatexWalker      # pylatexenc parsed AST (optional, for complex rules)
    preamble_end: int     # line number where \begin{document} appears
```

### 3.3 Context Tracking

The parser maintains a state machine while iterating lines:

```python
class ContextTracker:
    """Track whether current position is in math, verbatim, comment, etc."""

    def __init__(self):
        self.env_stack: list[str] = []
        self.in_inline_math = False

    def process_line(self, line: str) -> LineInfo:
        # 1. Check if line is a comment (starts with %)
        # 2. Update env_stack for \begin{} / \end{}
        # 3. Track inline math toggles ($)
        # 4. Return LineInfo with context flags
```

Math environments tracked: `$...$`, `$$...$$`, `\(...\)`, `\[...\]`, `equation`, `align`, `gather`, `multline`, `eqnarray`, `math`, `displaymath`.

Verbatim environments tracked: `verbatim`, `Verbatim`, `lstlisting`, `minted`, `alltt`.

---

## 4. Rule Engine (`engine.py`)

### 4.1 Rule Interface

Every rule implements a common interface:

```python
from abc import ABC, abstractmethod

@dataclass
class Issue:
    rule_id: str        # "P001"
    severity: str       # "error" | "warning" | "info"
    file: str           # "main.tex"
    line: int           # 42 (1-indexed)
    column: int         # 15 (1-indexed, 0 if not applicable)
    message: str        # Human-readable issue description
    suggestion: str     # How to fix it
    context: str        # The source line content for display

class Rule(ABC):
    rule_id: str        # e.g. "P001"
    name: str           # e.g. "Caption Missing Period"
    severity: str       # "error" | "warning" | "info"
    category: str       # "punctuation" | "spacing" | ...

    @abstractmethod
    def check(self, parsed_file: ParsedFile) -> list[Issue]:
        """Run this rule against a parsed file, return all found issues."""
        ...
```

### 4.2 Rule Types

Rules fall into two implementation patterns:

**Line-level rules** — iterate over `parsed_file.lines`, apply regex:

```python
class LineLevelRule(Rule):
    def check(self, parsed_file: ParsedFile) -> list[Issue]:
        issues = []
        for line_info in parsed_file.lines:
            if line_info.in_comment or line_info.in_verbatim:
                continue
            if line_info.number <= parsed_file.preamble_end:
                continue  # skip preamble
            issues.extend(self._check_line(line_info, parsed_file.path))
        return issues

    @abstractmethod
    def _check_line(self, line: LineInfo, filepath: str) -> list[Issue]:
        ...
```

**File-level rules** — analyze the whole file for consistency:

```python
class FileLevelRule(Rule):
    def check(self, parsed_file: ParsedFile) -> list[Issue]:
        # e.g. R001: collect all Figure/Fig. occurrences, check consistency
        ...
```

### 4.3 Rule Registry

```python
class RuleRegistry:
    _rules: dict[str, Rule] = {}

    @classmethod
    def register(cls, rule_class: type[Rule]):
        """Decorator to auto-register rules."""
        instance = rule_class()
        cls._rules[instance.rule_id] = instance
        return rule_class

    @classmethod
    def get_active_rules(cls, config: Config) -> list[Rule]:
        """Return rules filtered by config (severity, enabled/disabled)."""
        ...
```

Usage:
```python
@RuleRegistry.register
class CaptionMissingPeriod(LineLevelRule):
    rule_id = "P001"
    name = "Caption Missing Period"
    severity = "error"
    category = "punctuation"

    def _check_line(self, line: LineInfo, filepath: str) -> list[Issue]:
        match = re.search(r'\\caption\{([^}]*[^.\s])\s*\}', line.content)
        if match:
            return [Issue(
                rule_id=self.rule_id,
                severity=self.severity,
                file=filepath,
                line=line.number,
                column=match.start(),
                message="Caption does not end with a period.",
                suggestion="Add '.' before the closing '}' of \\caption.",
                context=line.content,
            )]
        return []
```

### 4.4 Engine Execution

```python
class LintEngine:
    def __init__(self, config: Config):
        self.rules = RuleRegistry.get_active_rules(config)

    def run(self, files: list[ParsedFile]) -> list[Issue]:
        all_issues = []
        for pf in files:
            for rule in self.rules:
                all_issues.extend(rule.check(pf))
        # Sort by file, then line number
        all_issues.sort(key=lambda i: (i.file, i.line, i.column))
        return all_issues
```

---

## 5. Reporter (`reporter.py` + `pdf_annotator.py`)

每次检测**同时生成两种输出**：

### 5.1 Markdown Report (`.md`)

结构化的文字报告，包含：
1. **Summary 表格**: 按 Error / Warning / Info 统计
2. **逐条 Issue 列表**: 每条包含规则 ID、位置、问题描述、修改建议、上下文代码块

```
#### 1. [PD07] **ERROR** - Page 6, Line 55
- **Problem**: Caption does not end with period.
- **Suggestion**: Add '.' at the end of the caption.
- **Context**:
  ` ` `
  Table 2: Forget Quality of Unlearning Algorithms
  ` ` `
```

### 5.2 Annotated PDF (`.pdf`)

使用 **PyMuPDF** 在原始 PDF 上直接添加标注：
- **红色高亮** = Error（如 caption 缺句号）
- **黄色高亮** = Warning（如直引号、僵尸行）
- **蓝色高亮** = Info（如 widow line）
- 每个高亮旁有 **批注图标**，点击弹出详细说明（规则 ID + 问题 + 修改建议）

实现位于 `pdf_annotator.py`，核心流程：
1. 根据 Issue 的 page/line 找到对应 `PDFLine` 的坐标 (x0, top, x1, bottom)
2. 在该位置添加 `highlight_annot`（高亮）和 `text_annot`（批注弹窗）

### 5.3 输出生成逻辑

```python
# CLI 自动生成两种输出：
# -o report  →  report.md + report_annotated.pdf
MarkdownReporter().generate(all_issues, "report.md")
annotate_pdf(src_pdf, "report_annotated.pdf", issues, parsed_pdf)
```

---

## 6. CLI Design (`cli.py`)

### 核心参数

| 参数 | 说明 |
|------|------|
| `--path, -p` | 输入文件或目录（`.tex`/`.pdf` 自动识别，可重复） |
| `--url` | Overleaf 项目 URL（需配合 `--token`） |
| `--output, -o` | 输出基础名（自动生成 `.md` + `_annotated.pdf`） |
| `--severity` | 最低报告级别：`all` / `error` / `warning` / `info` |
| `--disable-rules` | 禁用指定规则（如 `PD05 PD08`） |

### 输出说明

`-o report` 会生成：
- `report.md` — Markdown 格式的详细检测报告
- `report_annotated.pdf` — 在原始 PDF 上标注问题位置的副本

### Usage Examples

```bash
# 检测 PDF，生成 report.md + report_annotated.pdf
latex-checker -p paper.pdf -o report

# 检测 .tex 源文件（自动解析 \input{} 引用）
latex-checker -p ./my-paper/ -o report

# 同时检测源文件和 PDF
latex-checker -p main.tex -p paper.pdf -o report

# 从 Overleaf 拉取检测
latex-checker --url https://www.overleaf.com/project/abc123 \
              --token olp_xxxxx -o report

# 只看 Error 和 Warning
latex-checker -p paper.pdf --severity warning -o report

# 禁用直引号和僵尸行检测
latex-checker -p paper.pdf --disable-rules PD05 --disable-rules PD08 -o report
```

---

## 7. Configuration (`config.py`)

Optional `.latexcheckerrc` file (YAML) for per-project configuration:

```yaml
# .latexcheckerrc
severity: warning          # minimum severity to report
disable_rules:
  - T003                   # we use xelatex, non-ASCII is fine
  - L002                   # we don't care about line length
exclude:
  - "*.bib"
  - "preamble.tex"
reference_style:
  figure: "Fig."           # expected figure reference style
  table: "Table"
  equation: "Eq."
  section: "Section"
max_line_length: 100       # override default 120
```

---

## 8. Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| `pylatexenc` | >=2.10 | LaTeX AST parsing (environments, commands, math mode detection) |
| `regex` | >=2024.0 | Advanced regex (Unicode properties, lookbehind) |
| `jinja2` | >=3.1 | HTML report template rendering |
| `click` | >=8.0 | CLI argument parsing |
| `gitpython` | >=3.1 | Git clone for Overleaf access |
| `rich` | >=13.0 | Terminal colored output and progress bars |
| `pdfplumber` | >=0.10 | PDF text extraction with word-level position and font info |
| `pymupdf` | >=1.24 | PDF annotation — highlight issues and add comments on the original PDF |

**Python**: 3.11+

**Conda environment**: `qht_texcheck`

---

## 9. Implementation Phases

| Phase | Scope | Deliverable |
|-------|-------|-------------|
| **Phase 1** | Core pipeline skeleton | CLI + Fetcher (local only) + Parser + Engine + Reporter (basic HTML) |
| **Phase 2** | Rule implementation | All 38 source rules across 7 categories |
| **Phase 3** | PDF checking | PDF parser (column-aware) + 11 PDF rules (PD01-PD11) |
| **Phase 4** | Overleaf integration | Git-based fetcher with token auth |
| **Phase 5** | Polish | Rich terminal output, config file, filter/disable, tests |

### Phase 1 Priority (MVP)

Implement these rules first as they were explicitly requested:
1. **P001** — Caption missing period
2. **S001** — Double spaces
3. **P002** — Double period
4. **L001** — Zombie lines
5. **M001** — TODO/placeholder
6. **M002** — Duplicate words
7. **T001** — Straight quotes

This gives a working tool with the 7 most impactful rules.

---

## 10. Testing Strategy

```
tests/
├── test_rules.py          # Unit tests for each rule
├── test_parser.py         # Parser context tracking tests
├── test_engine.py         # Engine integration tests
├── test_fetcher.py        # Fetcher tests (mock git)
└── fixtures/
    ├── good.tex           # Clean file (0 issues expected)
    ├── bad_punctuation.tex
    ├── bad_spacing.tex
    └── bad_layout.tex
```

Each rule has at least 2 test cases: one positive (issue found) and one negative (no false positive).

```python
def test_P001_caption_missing_period():
    content = r'\caption{A comparison of models}'
    issues = run_single_rule("P001", content)
    assert len(issues) == 1
    assert issues[0].rule_id == "P001"

def test_P001_caption_with_period():
    content = r'\caption{A comparison of models.}'
    issues = run_single_rule("P001", content)
    assert len(issues) == 0
```

---

## 11. Directory Structure (Final)

```
/ssd/workspace/qht/latex-checker/
├── docs/
│   ├── rules.md              # Format rules specification (this companion doc)
│   └── architecture.md       # This document
├── latex_checker/
│   ├── __init__.py           # Package init, version
│   ├── cli.py                # Click CLI entry point
│   ├── fetcher.py            # Overleaf Git + local path fetchers
│   ├── parser.py             # LaTeX file parser + context tracker
│   ├── engine.py             # Rule engine + Issue model
│   ├── templates.py          # Template detection (ARR/IEEE/ICML/ICLR/NeurIPS)
│   ├── reporter.py           # Markdown + HTML report generators
│   ├── pdf_parser.py         # PDF text extraction (template-aware, column-aware)
│   ├── pdf_engine.py         # PDF rule engine
│   ├── pdf_annotator.py      # PDF annotation (PyMuPDF highlights + comments)
│   └── rules/
│       ├── __init__.py       # Auto-imports all rule modules
│       ├── punctuation.py    # P001-P008
│       ├── spacing.py        # S001-S005
│       ├── layout.py         # L001-L004
│       ├── reference.py      # R001-R006 (cross-file ProjectLevelRule)
│       ├── consistency.py    # C001-C004 (cross-file ProjectLevelRule)
│       ├── common.py         # M001-M006
│       ├── typography.py     # T001-T005
│       └── pdf_rules.py      # PD01-PD11 (PDF-only rules)
├── templates/
│   └── report.html           # Jinja2 HTML template
├── tests/
│   ├── test_rules.py
│   └── fixtures/
│       ├── sample.tex
│       └── project/          # Multi-file test fixture
├── pyproject.toml            # Project metadata + dependencies
└── README.md
```
