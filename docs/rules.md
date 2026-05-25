# LaTeX-Checker Format Rules

> Comprehensive formatting rules for English academic LaTeX papers.
> Each rule has: ID, severity, description, detection strategy, fix suggestion, and examples.

## Severity Levels

| Level | Symbol | Meaning |
|-------|--------|---------|
| **Error** | :red_circle: | Must fix — clearly wrong formatting |
| **Warning** | :yellow_circle: | Should fix — likely unintended or inconsistent |
| **Info** | :blue_circle: | Style suggestion — consider fixing |

---

## P — Punctuation (标点)

### P001: Caption Missing Period

| Field | Value |
|-------|-------|
| Severity | :red_circle: Error |
| Description | `\caption{...}` text does not end with a period (`.`). Academic style guides (e.g., IEEE, ACM) require captions to be complete sentences ending with a period. |
| Detection | Regex: `\\caption\{([^}]*[^.\s])\s*\}` — match caption content not ending with `.` |
| Suggestion | Add `.` before the closing `}` of `\caption`. |

**Bad:**
```latex
\caption{Comparison of accuracy across models}
```
**Good:**
```latex
\caption{Comparison of accuracy across models.}
```

---

### P002: Double Period

| Field | Value |
|-------|-------|
| Severity | :red_circle: Error |
| Description | Two consecutive periods (`..`) appear in text, which is almost always a typo. Ellipsis should use `\ldots` or `\dots`. |
| Detection | Regex: `(?<!\.)\.\.(?!\.)` — two dots not part of `...` |
| Suggestion | Remove the extra period, or use `\ldots` for ellipsis. |

**Bad:**
```latex
The results are shown in Table 1..
We observe that.. the model performs well.
```
**Good:**
```latex
The results are shown in Table 1.
We observe that \ldots the model performs well.
```

---

### P003: Space Before Punctuation

| Field | Value |
|-------|-------|
| Severity | :yellow_circle: Warning |
| Description | A space appears before `.`, `,`, `;`, or `:` in running text (outside math/commands). |
| Detection | Regex: `(?<=[a-zA-Z0-9])\s+[.,;:]` — space before punctuation after a word character. Exclude lines inside `\url{}`, `\path{}`, and verbatim environments. |
| Suggestion | Remove the space before the punctuation mark. |

**Bad:**
```latex
The accuracy is 95.3 , which is higher than the baseline .
```
**Good:**
```latex
The accuracy is 95.3, which is higher than the baseline.
```

---

### P004: Missing Space After Punctuation

| Field | Value |
|-------|-------|
| Severity | :yellow_circle: Warning |
| Description | A period, comma, semicolon, or colon is immediately followed by a letter without a space (outside URLs, file paths, and LaTeX commands). |
| Detection | Regex: `[.,;:][a-zA-Z]` — punctuation directly followed by a letter. Exclude `e.g.`, `i.e.`, `et al.`, file extensions (`.tex`, `.py`), and LaTeX commands. |
| Suggestion | Add a space after the punctuation mark. |

**Bad:**
```latex
The model converges quickly.However, the loss fluctuates.
```
**Good:**
```latex
The model converges quickly. However, the loss fluctuates.
```

---

### P005: Equation Missing Punctuation

| Field | Value |
|-------|-------|
| Severity | :yellow_circle: Warning |
| Description | A display equation (`\[...\]`, `equation`, `align`, etc.) is not followed by punctuation (`.` or `,`). Display equations are part of the sentence and should end with appropriate punctuation. |
| Detection | AST-based: find display math environments and check if the content or the first non-blank line after `\end{...}` starts with a lowercase letter (indicating the sentence continues without punctuation inside the equation). |
| Suggestion | Add `,` or `.` at the end of the equation content, before `\]` or `\end{...}`. |

**Bad:**
```latex
The loss function is defined as
\begin{equation}
  \mathcal{L} = -\sum_{i} y_i \log \hat{y}_i
\end{equation}
The model is trained using SGD.
```
**Good:**
```latex
The loss function is defined as
\begin{equation}
  \mathcal{L} = -\sum_{i} y_i \log \hat{y}_i.
\end{equation}
```

---

### P006: Parenthesis/Bracket Mismatch in Text

| Field | Value |
|-------|-------|
| Severity | :red_circle: Error |
| Description | Unmatched `(`, `)`, `[`, `]` in running text within a single paragraph (excluding math mode and LaTeX optional arguments). |
| Detection | Count open/close parentheses and brackets per paragraph, excluding math environments and command optional args. |
| Suggestion | Add the missing opening or closing bracket/parenthesis. |

---

### P007: Period After Abbreviation at Sentence End

| Field | Value |
|-------|-------|
| Severity | :blue_circle: Info |
| Description | Abbreviations like `etc.`, `et al.`, `e.g.`, `i.e.` at the end of a sentence should not have a double period. LaTeX treats a period after a capital letter differently; use `\@.` for correct spacing after abbreviations at sentence end. |
| Detection | Regex: `(etc|al)\.\s+[A-Z]` — check if LaTeX inter-sentence spacing is correct. |
| Suggestion | Use `etc.\@` or restructure the sentence. Do not add a second period. |

---

### P008: Comma Splice Before "which"

| Field | Value |
|-------|-------|
| Severity | :blue_circle: Info |
| Description | Detects potential confusion between restrictive `that` (no comma) and non-restrictive `which` (needs comma). If `which` appears without a preceding comma, it may be a grammar issue. |
| Detection | Regex: `[a-z]\s+which\s` — "which" not preceded by comma or preposition. |
| Suggestion | Consider: use `that` (no comma) for restrictive clauses, or add a comma before `which` for non-restrictive clauses. |

---

## S — Spacing (空格)

### S001: Double/Multiple Consecutive Spaces

| Field | Value |
|-------|-------|
| Severity | :yellow_circle: Warning |
| Description | Two or more consecutive spaces in source text. While LaTeX collapses multiple spaces, they indicate sloppy source and can mask other issues. |
| Detection | Regex: `(?<!\\)  +` — two or more spaces not after a backslash. Exclude lines that are purely indentation. |
| Suggestion | Replace with a single space. |

**Bad:**
```latex
The model  achieves  state-of-the-art results.
```
**Good:**
```latex
The model achieves state-of-the-art results.
```

---

### S002: Missing Non-Breaking Space Before `\cite`

| Field | Value |
|-------|-------|
| Severity | :yellow_circle: Warning |
| Description | `\cite` (or `\citep`, `\citet`) should be preceded by a non-breaking space (`~`) to prevent a line break between the text and the citation. |
| Detection | Regex: `[a-zA-Z0-9]\s\\cite[pt]?\{` — regular space before `\cite`. |
| Suggestion | Replace the space with `~`: `results~\cite{...}`. |

**Bad:**
```latex
as shown in previous work \cite{smith2024}.
```
**Good:**
```latex
as shown in previous work~\cite{smith2024}.
```

---

### S003: Missing Non-Breaking Space Before `\ref`

| Field | Value |
|-------|-------|
| Severity | :yellow_circle: Warning |
| Description | `\ref`, `\eqref`, `\autoref`, `\cref` should be preceded by `~` to prevent a line break between the label word (Figure, Table, etc.) and the reference number. |
| Detection | Regex: `(Figure|Table|Section|Equation|Fig\.|Tab\.|Sec\.|Eq\.)\s\\(ref|eqref|autoref|cref)\{` |
| Suggestion | Replace space with `~`: `Figure~\ref{...}`. |

**Bad:**
```latex
As shown in Figure \ref{fig:model}.
```
**Good:**
```latex
As shown in Figure~\ref{fig:model}.
```

---

### S004: Trailing Whitespace

| Field | Value |
|-------|-------|
| Severity | :blue_circle: Info |
| Description | Lines ending with spaces or tabs. While harmless in LaTeX, they are noise in version control diffs. |
| Detection | Regex: `[ \t]+$` on each line. |
| Suggestion | Remove trailing whitespace. |

---

### S005: Tab Character in Source

| Field | Value |
|-------|-------|
| Severity | :blue_circle: Info |
| Description | Tab characters (`\t`) mixed with spaces for indentation can cause inconsistent alignment across editors. |
| Detection | Regex: `\t` in non-verbatim lines. |
| Suggestion | Replace tabs with spaces (2 or 4 spaces per tab). |

---

## L — Layout (排版)

### L001: Zombie Line (Orphan Short Line)

| Field | Value |
|-------|-------|
| Severity | :yellow_circle: Warning |
| Description | A line in source contains only 1-2 words (excluding LaTeX commands, blank lines, and environment markers), suggesting a bad manual line break or incomplete editing. In the compiled PDF, this often results in an awkwardly short last line of a paragraph. |
| Detection | For non-command, non-blank lines: count word tokens. Flag if word count <= 2 AND the line is not the start of a paragraph (previous line is not blank) AND the line is not inside a math/verbatim environment. |
| Suggestion | Merge with the previous line, or rewrite to avoid the short fragment. |

**Bad:**
```latex
The model achieves state-of-the-art results on all
benchmarks.
```
**Good:**
```latex
The model achieves state-of-the-art results on all benchmarks.
```

---

### L002: Excessively Long Source Line

| Field | Value |
|-------|-------|
| Severity | :blue_circle: Info |
| Description | Source lines exceeding 120 characters reduce readability and make diffs harder to review. |
| Detection | `len(line) > 120` for non-URL, non-path lines. |
| Suggestion | Break the line at a natural point (after a sentence or clause). |

---

### L003: Multiple Consecutive Blank Lines

| Field | Value |
|-------|-------|
| Severity | :blue_circle: Info |
| Description | Three or more consecutive blank lines in source. In LaTeX, one blank line starts a new paragraph; multiple blank lines have no additional effect but clutter the source. |
| Detection | Track consecutive blank line count. Flag when count >= 3. |
| Suggestion | Reduce to a single blank line (or two at most for visual section separation). |

---

### L004: Paragraph Starting with Lowercase

| Field | Value |
|-------|-------|
| Severity | :yellow_circle: Warning |
| Description | The first word of a new paragraph (after a blank line) starts with a lowercase letter. This usually indicates an unintended paragraph break or a missing capitalization. |
| Detection | After a blank line, check if the first non-command character is lowercase `[a-z]`. Exclude lines starting with `\`, `%`, or inside environments. |
| Suggestion | Capitalize the first word, or remove the accidental blank line. |

---

## R — Reference (引用)

### R001: Inconsistent Figure Reference Style

| Field | Value |
|-------|-------|
| Severity | :yellow_circle: Warning |
| Description | Mixed use of `Figure`, `Fig.`, `figure`, `fig.` when referencing figures. Academic papers should use one consistent style throughout. |
| Detection | Collect all patterns matching `(Figure|Fig\.|figure|fig\.)\s*[~\\]` and flag if more than one variant is used. |
| Suggestion | Choose one style (e.g., `Fig.` for IEEE, `Figure` for most others) and use it consistently. |

---

### R002: Inconsistent Table Reference Style

| Field | Value |
|-------|-------|
| Severity | :yellow_circle: Warning |
| Description | Mixed use of `Table`, `Tab.`, `table`, `tab.` for table references. |
| Detection | Same approach as R001, for table reference variants. |
| Suggestion | Use one consistent style throughout the paper. |

---

### R003: Inconsistent Equation Reference Style

| Field | Value |
|-------|-------|
| Severity | :yellow_circle: Warning |
| Description | Mixed use of `Equation`, `Eq.`, `equation`, `eq.` for equation references. |
| Detection | Same approach as R001, for equation reference variants. |
| Suggestion | Use one consistent style. Consider `\eqref{}` for uniform formatting. |

---

### R004: Inconsistent Section Reference Style

| Field | Value |
|-------|-------|
| Severity | :yellow_circle: Warning |
| Description | Mixed use of `Section`, `Sec.`, `section`, `sec.` for section references. |
| Detection | Same approach as R001, for section reference variants. |
| Suggestion | Use one consistent style throughout. |

---

### R005: Missing `\label` After Float Environment

| Field | Value |
|-------|-------|
| Severity | :yellow_circle: Warning |
| Description | A `\begin{figure}`, `\begin{table}`, or `\begin{equation}` environment does not contain a `\label{...}`. Without a label, the float cannot be cross-referenced. |
| Detection | AST/regex: find `\begin{figure/table/equation}` blocks and check if `\label{` appears before the corresponding `\end{...}`. |
| Suggestion | Add `\label{fig:xxx}` / `\label{tab:xxx}` / `\label{eq:xxx}` inside the environment. |

---

### R006: Hardcoded Cross-Reference Number

| Field | Value |
|-------|-------|
| Severity | :yellow_circle: Warning |
| Description | Text like "Figure 3", "Table 2", "Section 4.1" with a hardcoded number instead of `\ref{}`. Hardcoded numbers break when content is reordered. |
| Detection | Regex: `(Figure|Table|Section|Equation|Fig\.|Tab\.|Sec\.|Eq\.)\s+\d` — a reference word followed by a literal digit, not `\ref`. |
| Suggestion | Replace with `Figure~\ref{fig:xxx}` using the appropriate label. |

---

## C — Consistency (一致性)

### C001: Inconsistent Abbreviation Usage

| Field | Value |
|-------|-------|
| Severity | :blue_circle: Info |
| Description | Mixed usage of abbreviation forms: `e.g.` vs `eg`, `i.e.` vs `ie`, `et al.` vs `et al` (without period). |
| Detection | Search for all variants of common abbreviations and flag inconsistency. |
| Suggestion | Use the standard forms with periods: `e.g.,` `i.e.,` `et al.` (and follow with a comma after `e.g.,` and `i.e.,`). |

---

### C002: Inconsistent Section Title Capitalization

| Field | Value |
|-------|-------|
| Severity | :blue_circle: Info |
| Description | Section/subsection titles use mixed capitalization styles — some use Title Case ("Related Work") while others use sentence case ("Related work"). |
| Detection | Extract all `\section{...}` and `\subsection{...}` titles, classify each as title case or sentence case, and flag if both styles are used. |
| Suggestion | Choose one style and apply consistently. Title Case is more common in CS conferences (ACL, NeurIPS, ICML). |

---

### C003: Inconsistent List Punctuation

| Field | Value |
|-------|-------|
| Severity | :blue_circle: Info |
| Description | Items in `itemize`/`enumerate` environments have inconsistent ending punctuation — some end with `.`, some with `;`, some with nothing. |
| Detection | Collect the last character of each `\item` content within the same list environment. |
| Suggestion | Use consistent punctuation: period for complete sentences, semicolons for phrase-style lists. |

---

### C004: First Person Inconsistency

| Field | Value |
|-------|-------|
| Severity | :blue_circle: Info |
| Description | Mixed use of "I/my" (singular first person) and "we/our" (plural first person) in the paper. Single-author papers should pick one; multi-author papers should use "we". |
| Detection | Search for `\bI\b`, `\bmy\b`, `\bwe\b`, `\bour\b` in text lines (not in comments or commands). |
| Suggestion | Use "we" consistently for multi-author papers. |

---

## M — Common Mistakes (常见错误)

### M001: TODO / FIXME / Placeholder Text

| Field | Value |
|-------|-------|
| Severity | :red_circle: Error |
| Description | Debug markers like `TODO`, `FIXME`, `XXX`, `???`, `TBD`, or placeholder text (`Lorem ipsum`) left in the document. |
| Detection | Regex (case-insensitive): `\b(TODO|FIXME|HACK|XXX|TBD)\b`, `\?\?\?`, `Lorem ipsum`. Exclude comments (`%` lines) if desired, but even commented TODOs may be worth flagging. |
| Suggestion | Address or remove the TODO/placeholder before submission. |

---

### M002: Duplicate Adjacent Words

| Field | Value |
|-------|-------|
| Severity | :red_circle: Error |
| Description | The same word appears twice in a row ("the the", "is is", "of of"), almost always a typo. |
| Detection | Regex: `\b(\w+)\s+\1\b` — word boundary, word, whitespace, same word. Case-insensitive. Exclude intentional patterns like "had had", "that that". |
| Suggestion | Remove the duplicate word. |

**Bad:**
```latex
The the model achieves high accuracy.
```
**Good:**
```latex
The model achieves high accuracy.
```

---

### M003: `\begin` Without Matching `\end`

| Field | Value |
|-------|-------|
| Severity | :red_circle: Error |
| Description | An environment opened with `\begin{xxx}` is not closed with `\end{xxx}` in the same file (or vice versa). |
| Detection | Stack-based matching: push `\begin{xxx}`, pop on `\end{xxx}`, flag mismatches. Handle `\input` includes if possible. |
| Suggestion | Add the missing `\end{xxx}` or `\begin{xxx}`. |

---

### M004: Commented-Out Large Block

| Field | Value |
|-------|-------|
| Severity | :blue_circle: Info |
| Description | More than 5 consecutive lines starting with `%` (excluding preamble/header comments). Suggests leftover draft content that should be removed before submission. |
| Detection | Count consecutive `%`-prefixed lines. Flag blocks > 5 lines that are not at the file start. |
| Suggestion | Remove commented-out blocks, or use `\iffalse ... \fi` if you must keep them temporarily. |

---

### M005: Sentence Starting with Lowercase After Period

| Field | Value |
|-------|-------|
| Severity | :yellow_circle: Warning |
| Description | After a period followed by one or more spaces, the next word starts with a lowercase letter (not a known abbreviation or LaTeX command). Indicates a missing capital letter. |
| Detection | Regex: `\.\s+[a-z]` — period, spaces, lowercase letter. Exclude known patterns: `et al.`, `e.g.`, `i.e.`, `vs.`, file extensions. |
| Suggestion | Capitalize the first word of the new sentence. |

---

### M006: Unescaped Special Characters

| Field | Value |
|-------|-------|
| Severity | :yellow_circle: Warning |
| Description | Special LaTeX characters (`%`, `&`, `_`, `#`, `$`) used in running text without escaping. This can cause compilation errors or unexpected behavior. |
| Detection | Regex: find `%`, `&`, `_`, `#` in text context (not in commands, math mode, or comments). `$` is trickier — it toggles math mode. |
| Suggestion | Escape with backslash: `\%`, `\&`, `\_`, `\#`, `\$`. |

---

## T — Typography (排版细节)

### T001: Straight Quotes Instead of LaTeX Quotes

| Field | Value |
|-------|-------|
| Severity | :yellow_circle: Warning |
| Description | Using `"..."` (straight double quotes) instead of LaTeX-style `` `'...' `` or ` ``...'' `. Straight quotes render incorrectly in PDF output. |
| Detection | Regex: `"[^"]*"` — straight double quotes enclosing text. Exclude `\url{}`, `\verb`, and verbatim environments. |
| Suggestion | Replace `"text"` with `` ``text'' ``. |

**Bad:**
```latex
The so-called "attention mechanism" is widely used.
```
**Good:**
```latex
The so-called ``attention mechanism'' is widely used.
```

---

### T002: Wrong Dash Usage

| Field | Value |
|-------|-------|
| Severity | :yellow_circle: Warning |
| Description | Incorrect dash usage: single hyphen `-` used where en-dash `--` (number ranges) or em-dash `---` (parenthetical) is needed, or vice versa. |
| Detection | Regex patterns: `\d-\d` (digit-hyphen-digit should be en-dash `--`), ` - ` (space-hyphen-space should be em-dash `---`). |
| Suggestion | Use `-` for hyphenation, `--` for ranges (1--10), `---` for em-dashes. |

**Bad:**
```latex
Pages 1-10 show the results.
The model - which is large - performs well.
```
**Good:**
```latex
Pages 1--10 show the results.
The model---which is large---performs well.
```

---

### T003: Non-ASCII Characters in Text

| Field | Value |
|-------|-------|
| Severity | :blue_circle: Info |
| Description | Non-ASCII characters (accented letters, Unicode symbols, CJK characters) that may not render correctly depending on the LaTeX engine (pdflatex vs xelatex/lualatex). |
| Detection | Regex: `[^\x00-\x7F]` — any byte outside ASCII range. Exclude files using `\usepackage[utf8]{inputenc}` or known xelatex/lualatex projects. |
| Suggestion | For pdflatex: use LaTeX commands (`\'{e}` for e). For xelatex/lualatex: ensure `fontspec` is loaded. |

---

### T004: Ellipsis as Three Dots

| Field | Value |
|-------|-------|
| Severity | :blue_circle: Info |
| Description | Using `...` (three literal periods) instead of `\ldots` or `\dots`. The LaTeX commands produce properly spaced ellipsis. |
| Detection | Regex: `(?<!\.)\.\.\.(?!\.)` — exactly three dots not part of a longer sequence. Exclude verbatim and URL contexts. |
| Suggestion | Replace `...` with `\ldots` (text) or `\dots` (math). |

---

### T005: Incorrect Math-Text Boundary

| Field | Value |
|-------|-------|
| Severity | :blue_circle: Info |
| Description | Variable names or short math expressions in running text not enclosed in `$...$`. E.g., writing `the variable x` instead of `the variable $x$`. Also detects text words inside math mode that should use `\text{}`. |
| Detection | Heuristic: single letters `[a-z]` surrounded by spaces in sentences discussing mathematical objects. Hard to detect reliably — use conservative patterns. |
| Suggestion | Wrap math variables in `$...$`: `the variable $x$`. Use `\text{...}` for words in math mode. |

---

## Rule Summary Table

| ID | Category | Severity | Short Description |
|----|----------|----------|-------------------|
| P001 | Punctuation | Error | Caption missing period |
| P002 | Punctuation | Error | Double period `..` |
| P003 | Punctuation | Warning | Space before punctuation |
| P004 | Punctuation | Warning | Missing space after punctuation |
| P005 | Punctuation | Warning | Equation missing punctuation |
| P006 | Punctuation | Error | Parenthesis/bracket mismatch |
| P007 | Punctuation | Info | Abbreviation period at sentence end |
| P008 | Punctuation | Info | Comma splice before "which" |
| S001 | Spacing | Warning | Double/multiple spaces |
| S002 | Spacing | Warning | Missing `~` before `\cite` |
| S003 | Spacing | Warning | Missing `~` before `\ref` |
| S004 | Spacing | Info | Trailing whitespace |
| S005 | Spacing | Info | Tab characters |
| L001 | Layout | Warning | Zombie line (1-2 words) |
| L002 | Layout | Info | Line > 120 characters |
| L003 | Layout | Info | Multiple blank lines |
| L004 | Layout | Warning | Paragraph starts with lowercase |
| R001 | Reference | Warning | Inconsistent Figure style |
| R002 | Reference | Warning | Inconsistent Table style |
| R003 | Reference | Warning | Inconsistent Equation style |
| R004 | Reference | Warning | Inconsistent Section style |
| R005 | Reference | Warning | Missing `\label` in float |
| R006 | Reference | Warning | Hardcoded reference number |
| C001 | Consistency | Info | Inconsistent abbreviations |
| C002 | Consistency | Info | Inconsistent title capitalization |
| C003 | Consistency | Info | Inconsistent list punctuation |
| C004 | Consistency | Info | First person inconsistency |
| M001 | Mistakes | Error | TODO/FIXME/placeholder text |
| M002 | Mistakes | Error | Duplicate adjacent words |
| M003 | Mistakes | Error | `\begin`/`\end` mismatch |
| M004 | Mistakes | Info | Large commented-out block |
| M005 | Mistakes | Warning | Lowercase after period |
| M006 | Mistakes | Warning | Unescaped special characters |
| T001 | Typography | Warning | Straight quotes |
| T002 | Typography | Warning | Wrong dash usage |
| T003 | Typography | Info | Non-ASCII characters |
| T004 | Typography | Info | Three dots instead of `\ldots` |
| T005 | Typography | Info | Math-text boundary issue |

---

## PD — PDF-Only Rules (编译输出检测)

These rules operate on the compiled PDF, catching issues only visible in the rendered output. Use `--pdf paper.pdf`.

| ID | Category | Severity | Short Description |
|----|----------|----------|-------------------|
| PD01 | Punctuation | Error | Double period in rendered text |
| PD02 | Spacing | Warning | Abnormally large word gap (visible double space) |
| PD03 | Common | Error | TODO/FIXME appears in compiled PDF |
| PD04 | Common | Error | Duplicate adjacent word in rendered text |
| PD05 | Typography | Warning | Straight quote character in PDF |
| PD06 | Typography | Warning | Hyphen in number range (should be en-dash) |
| PD07 | Punctuation | Error | Caption missing period (detected in PDF) |
| PD08 | Layout | Warning | Zombie line: very short last line of paragraph |
| PD09 | Layout | Warning | Text overflowing right margin (overfull hbox) |
| PD10 | Layout | Info | Widow line (paragraph end alone at page top) |
| PD11 | Layout | Info | Orphan line (paragraph start alone at page bottom) |

**Column-aware**: The PDF parser automatically detects two-column layouts and splits text accordingly, avoiding false positives from inter-column gaps.
