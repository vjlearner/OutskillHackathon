from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass
class LoadedLog:
    filename: str
    content: str
    lines: list[str]


class LogReader:
    def load_file(self, path: str) -> LoadedLog:
        file_path = Path(path)
        content = file_path.read_text(encoding="utf-8")
        return LoadedLog(filename=file_path.name, content=content, lines=content.splitlines())

    def load_upload(self, filename: str, content: bytes) -> LoadedLog:
        text = content.decode("utf-8", errors="replace")
        return LoadedLog(filename=filename, content=text, lines=text.splitlines())
