"""LaTeX file parser with context tracking and \\input/\\include resolution."""

from __future__ import annotations

import re
from pathlib import Path

from latex_checker.engine import LineInfo, ParsedFile

MATH_ENVS = {
    "equation", "equation*", "align", "align*", "gather", "gather*",
    "multline", "multline*", "eqnarray", "eqnarray*", "math",
    "displaymath", "flalign", "flalign*",
}

VERBATIM_ENVS = {
    "verbatim", "Verbatim", "lstlisting", "minted", "alltt", "comment",
}

_BEGIN_RE = re.compile(r"\\begin\{(\w+\*?)\}")
_END_RE = re.compile(r"\\end\{(\w+\*?)\}")
_INPUT_RE = re.compile(r"\\(?:input|include)\{([^}]+)\}")


class ContextTracker:
    """Track whether current position is in math, verbatim, comment, etc."""

    def __init__(self):
        self.env_stack: list[str] = []
        self.in_inline_math = False

    @property
    def in_math(self) -> bool:
        if self.in_inline_math:
            return True
        return any(e in MATH_ENVS for e in self.env_stack)

    @property
    def in_verbatim(self) -> bool:
        return any(e in VERBATIM_ENVS for e in self.env_stack)

    def process_line(self, lineno: int, raw: str) -> LineInfo:
        stripped = raw.rstrip("\n").rstrip()
        is_comment = stripped.lstrip().startswith("%")

        if not is_comment and not self.in_verbatim:
            for m in _BEGIN_RE.finditer(raw):
                self.env_stack.append(m.group(1))
            for m in _END_RE.finditer(raw):
                env = m.group(1)
                if env in self.env_stack:
                    self.env_stack.remove(env)

            dollar_count = raw.count("$") - raw.count("\\$")
            if dollar_count % 2 == 1:
                self.in_inline_math = not self.in_inline_math

        return LineInfo(
            number=lineno,
            content=raw.rstrip("\n"),
            stripped=stripped,
            in_math=self.in_math,
            in_verbatim=self.in_verbatim,
            in_comment=is_comment,
            env_stack=list(self.env_stack),
        )


class LatexParser:
    """Parse .tex files with \\input/\\include resolution."""

    def parse(self, filepath: str | Path) -> ParsedFile:
        filepath = Path(filepath)
        content = filepath.read_text(encoding="utf-8", errors="replace")
        lines_raw = content.split("\n")

        tracker = ContextTracker()
        lines: list[LineInfo] = []
        preamble_end = 0

        for i, raw in enumerate(lines_raw, start=1):
            line_info = tracker.process_line(i, raw)
            lines.append(line_info)
            if r"\begin{document}" in raw:
                preamble_end = i

        return ParsedFile(
            path=str(filepath),
            lines=lines,
            preamble_end=preamble_end,
        )

    def resolve_inputs(self, tex_files: list[Path]) -> list[Path]:
        """Scan all tex_files for \\input{}/\\include{} and add any
        referenced files that aren't already in the list.

        Overleaf projects typically have main.tex \\input{sections/intro}
        where the .tex extension may be omitted.
        """
        known = set(p.resolve() for p in tex_files)
        result = list(tex_files)

        # Build a set of all project root dirs for relative path resolution
        roots: set[Path] = set()
        for p in tex_files:
            roots.add(p.parent)
            # Also add grandparent in case files are in subdirs
            roots.add(p.parent.parent)

        for tex_file in list(tex_files):
            try:
                content = tex_file.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            for m in _INPUT_RE.finditer(content):
                ref = m.group(1).strip()
                # Try finding the referenced file
                candidates = []
                for root in roots:
                    candidates.append(root / ref)
                    if not ref.endswith(".tex"):
                        candidates.append(root / (ref + ".tex"))

                for candidate in candidates:
                    resolved = candidate.resolve()
                    if resolved.is_file() and resolved not in known:
                        known.add(resolved)
                        result.append(resolved)

        return sorted(set(result))
