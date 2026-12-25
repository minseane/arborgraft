"""Distribution identity is fixed at export, independent of project folders."""
from pathlib import Path
from typing import NamedTuple
import tomllib

ROOT = Path(__file__).resolve().parents[2]


class Layout(NamedTuple):
    projects_dir: str


def is_core(root):
    return (Path(root) / "tools/export_public.py").is_file()


def detect_layout(root):
    return Layout("10_PROJECTS" if is_core(root) else "workspaces")


def version(root):
    project = tomllib.loads((Path(root) / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    if project["name"] != "arborgraft":
        raise ValueError("Open the ArborGraft installation folder.")
    return project["version"]
