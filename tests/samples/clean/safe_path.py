from pathlib import Path

BASE = Path("/srv/files").resolve()


def read_file(name: str) -> str:
    target = (BASE / name).resolve()
    if not target.is_relative_to(BASE):
        raise ValueError("path escapes base directory")
    return target.read_text()
