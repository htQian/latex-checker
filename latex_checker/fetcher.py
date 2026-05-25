"""Source fetchers: Overleaf Git clone and local path."""

from __future__ import annotations

import re
import tempfile
from pathlib import Path

import git


class LocalFetcher:
    """Fetch .tex files from a local directory or single file."""

    def __init__(self, path: str):
        self.path = Path(path)

    def fetch(self) -> list[Path]:
        if self.path.is_file():
            return [self.path]
        if self.path.is_dir():
            return sorted(self.path.rglob("*.tex"))
        raise FileNotFoundError(f"Path not found: {self.path}")


class OverleafFetcher:
    """Fetch .tex files by cloning an Overleaf project via Git."""

    def __init__(self, project_url: str, token: str):
        self.project_id = self._extract_project_id(project_url)
        self.token = token
        self._tmpdir: tempfile.TemporaryDirectory | None = None

    @staticmethod
    def _extract_project_id(url: str) -> str:
        m = re.search(r"(?:overleaf\.com/(?:project|read|[0-9a-f]{24}))/?([0-9a-f]{24})?", url)
        if m and m.group(1):
            return m.group(1)
        parts = url.rstrip("/").split("/")
        candidate = parts[-1]
        if re.match(r"^[0-9a-f]{24}$", candidate):
            return candidate
        raise ValueError(f"Cannot extract Overleaf project ID from: {url}")

    def fetch(self, dest_dir: str | None = None) -> list[Path]:
        git_url = f"https://git.overleaf.com/{self.project_id}"
        if dest_dir is None:
            self._tmpdir = tempfile.TemporaryDirectory(prefix="latex-checker-")
            dest_dir = self._tmpdir.name

        env = {"GIT_TERMINAL_PROMPT": "0"}
        clone_url = f"https://git:{self.token}@git.overleaf.com/{self.project_id}"
        git.Repo.clone_from(clone_url, dest_dir, env=env)
        return sorted(Path(dest_dir).rglob("*.tex"))


def create_fetcher(url: str | None = None, path: str | None = None,
                   token: str | None = None):
    """Factory to create the appropriate fetcher."""
    if url:
        if not token:
            raise ValueError("Overleaf URL requires --token or OVERLEAF_TOKEN env var")
        return OverleafFetcher(url, token)
    if path:
        return LocalFetcher(path)
    raise ValueError("Must provide --url or --path")
