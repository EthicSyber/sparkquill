"""Check the two wheels against each other, then install sparkquill-core and build a site with it.

    python -m build && python -m build --wheel packaging/core --outdir dist-core
    python scripts/check_packages.py dist dist-core

Both must hold the same code and web app. Only the full one may hold SparkQuill's content.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import venv
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from sparkquill.starter import CONTENT, WEB_CONTENT  # noqa: E402

DATA = "sparkquill/data/"
CONTENT_PATHS = tuple(DATA + p for p in (*(f"{c}/" for c in CONTENT), *(f"web/{p}" for p in WEB_CONTENT)))


def wheel_in(folder: str) -> Path:
    wheels = list(Path(folder).glob("*.whl"))
    if len(wheels) != 1:
        raise SystemExit(f"{folder}: expected one wheel, found {len(wheels)}. Empty the folder and build again.")
    return wheels[0]


def files(wheel: Path) -> dict[str, int]:
    with zipfile.ZipFile(wheel) as z:
        return {i.filename: i.CRC for i in z.infolist() if ".dist-info/" not in i.filename}


def in_repository() -> set[str]:
    """Every tracked content file that has to be in the full wheel."""
    listed = subprocess.run(["git", "ls-files", "-z", "web", *CONTENT], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return {DATA + name for name in listed.split("\0") if name and (ROOT / name).is_file()}


def main(full_dir: str, core_dir: str) -> None:
    full_wheel, core_wheel = wheel_in(full_dir), wheel_in(core_dir)
    full, core = files(full_wheel), files(core_wheel)
    content = {name for name in full if name.startswith(CONTENT_PATHS)}
    problems = [f"in sparkquill-core, but it is content: {n}" for n in core if n.startswith(CONTENT_PATHS)]
    problems += [f"missing from sparkquill-core: {n}" for n in sorted(set(full) - content - set(core))]
    problems += [f"only in sparkquill-core: {n}" for n in sorted(set(core) - set(full))]
    problems += [f"differs between the two: {n}" for n in sorted(set(core) & set(full)) if core[n] != full[n]]
    problems += [f"missing from sparkquill: {n}" for n in sorted(in_repository() - set(full))]
    if full_wheel.name.split("-")[1] != core_wheel.name.split("-")[1]:
        problems.append(f"the versions differ: {full_wheel.name}, {core_wheel.name}")
    if problems:
        raise SystemExit("\n".join(problems))

    with tempfile.TemporaryDirectory() as tmp:
        env = Path(tmp) / "venv"
        venv.create(env, with_pip=True)
        bin_dir = env / ("Scripts" if os.name == "nt" else "bin")
        subprocess.run([bin_dir / "python", "-m", "pip", "install", "-q", "--no-index", core_wheel.resolve()], check=True)
        command, site = bin_dir / "sparkquill", Path(tmp) / "my-site"
        subprocess.run([command, "init", site], cwd=tmp, check=True)
        subprocess.run([command, "build"], cwd=site, check=True)
    print(f"{full_wheel.name}: {len(full)} files, {full_wheel.stat().st_size / 1e6:.1f} MB")
    print(f"{core_wheel.name}: {len(core)} files, {core_wheel.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2])
