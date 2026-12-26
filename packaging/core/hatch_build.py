"""Chooses the files of the sparkquill-core wheel: what sparkquill has, minus the content.

The list of what counts as content is ``CONTENT`` and ``WEB_CONTENT`` in ``sparkquill.starter``, so a new
page or script goes into both packages by itself. ``scripts/check_packages.py`` checks the result.
"""
import sys
from pathlib import Path

from hatchling.builders.hooks.plugin.interface import BuildHookInterface

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from sparkquill.docpages import SOURCES  # noqa: E402
from sparkquill.starter import WEB_CONTENT  # noqa: E402

#: Repository path -> path in the wheel. The folders in CONTENT are left out by not being here.
PARTS = {
    "src/sparkquill": "sparkquill",
    "web": "sparkquill/data/web",
    "starter": "sparkquill/data/starter",
    "schema/deck.schema.json": "sparkquill/data/deck.schema.json",
    "schema/lab.schema.json": "sparkquill/data/lab.schema.json",
    **{f"docs/{name}": f"sparkquill/data/docs/{name}" for name in SOURCES},
    "LICENSE": "sparkquill/data/LICENSE",
}
SKIP = {"__pycache__", ".DS_Store"}


def is_content(path: str) -> bool:
    return any(path == f"web/{part}" or path.startswith(f"web/{part}/") for part in WEB_CONTENT)


class CoreFiles(BuildHookInterface):
    def initialize(self, version, build_data):
        for source, target in PARTS.items():
            top = ROOT / source
            for file in sorted(top.rglob("*")) if top.is_dir() else [top]:
                rel = file.relative_to(ROOT).as_posix()
                if file.is_file() and not SKIP & set(file.parts) and not is_content(rel):
                    inside = file.relative_to(top).as_posix() if top.is_dir() else ""
                    build_data["force_include"][str(file)] = f"{target}/{inside}" if inside else target
