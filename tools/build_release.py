"""Build, verify, and archive the Windows release artifacts."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path


VERSION = "1.0.0"
ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
APP_DIR = DIST / "RTAI Jingle"
PORTABLE_BASE = DIST / f"RTAI-Jingle-Portable-{VERSION}-win64"


def run(command: list[str], *, cwd: Path = ROOT) -> None:
    print("+", subprocess.list2cmdline(command), flush=True)
    subprocess.run(command, cwd=cwd, check=True)


def require_runtime_assets() -> None:
    required = [
        ROOT / "assets" / "branding" / "rtai.ico",
        ROOT / "assets" / "bin" / "ffmpeg.exe",
        ROOT / "assets" / "bin" / "ffprobe.exe",
        ROOT / "assets" / "music" / "library.json",
    ]
    missing = [str(path) for path in required if not path.is_file()]
    if missing:
        raise SystemExit("Missing release assets:\n" + "\n".join(missing))


def clean_owned_path(path: Path) -> None:
    resolved = path.resolve()
    if resolved.parent != DIST.resolve() and resolved.parent != ROOT.resolve():
        raise RuntimeError(f"Refusing to clean path outside the project: {resolved}")
    if resolved.is_dir():
        shutil.rmtree(resolved)
    elif resolved.exists():
        resolved.unlink()


def build_portable(*, clean: bool = True) -> Path:
    require_runtime_assets()
    if clean:
        clean_owned_path(ROOT / "build")
    clean_owned_path(APP_DIR)
    zip_path = PORTABLE_BASE.with_suffix(".zip")
    clean_owned_path(zip_path)
    command = [sys.executable, "-m", "PyInstaller", "--noconfirm"]
    if clean:
        command.append("--clean")
    command.extend(
        [
            "--log-level",
            "WARN",
            str(ROOT / "packaging" / "RTAI-Jingle.spec"),
        ]
    )
    run(command)
    executable = APP_DIR / "RTAI Jingle.exe"
    if not executable.is_file():
        raise RuntimeError(f"PyInstaller did not create {executable}")

    for source in (
        ROOT / "README.md",
        ROOT / "LICENSE",
        ROOT / "THIRD_PARTY_NOTICES.md",
        ROOT / "ACADEMIC_METHODS_AND_PROMPTS.md",
    ):
        shutil.copy2(source, APP_DIR / source.name)
    shutil.copytree(ROOT / "docs", APP_DIR / "docs", dirs_exist_ok=True)
    shutil.copytree(ROOT / "examples", APP_DIR / "examples", dirs_exist_ok=True)

    run([str(executable), "--self-test"])
    archive = Path(shutil.make_archive(str(PORTABLE_BASE), "zip", DIST, APP_DIR.name))
    print(f"Portable archive: {archive} ({archive.stat().st_size / 1024**2:.1f} MiB)")
    return archive


def find_iscc() -> Path:
    configured = os.environ.get("ISCC_PATH")
    candidates = [
        Path(configured) if configured else Path("__missing__"),
        Path(os.environ.get("ProgramFiles(x86)", "C:/Program Files (x86)"))
        / "Inno Setup 6"
        / "ISCC.exe",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Inno Setup 6" / "ISCC.exe",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    located = shutil.which("ISCC")
    if located:
        return Path(located)
    raise RuntimeError("Inno Setup 6 compiler (ISCC.exe) was not found.")


def build_installer(*, clean: bool = True) -> Path:
    if not (APP_DIR / "RTAI Jingle.exe").is_file():
        build_portable(clean=clean)
    installer = DIST / f"RTAI-Jingle-Setup-{VERSION}.exe"
    clean_owned_path(installer)
    run([str(find_iscc()), "/Qp", str(ROOT / "packaging" / "RTAI-Jingle.iss")])
    if not installer.is_file():
        raise RuntimeError("Inno Setup did not create the expected installer.")
    print(f"Installer: {installer} ({installer.stat().st_size / 1024**2:.1f} MiB)")
    return installer


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--portable", action="store_true")
    parser.add_argument("--installer", action="store_true")
    parser.add_argument(
        "--incremental",
        action="store_true",
        help="reuse PyInstaller analysis cache for a local iteration",
    )
    args = parser.parse_args()
    portable = args.portable or not (args.portable or args.installer)
    installer = args.installer or not (args.portable or args.installer)
    if portable:
        build_portable(clean=not args.incremental)
    if installer:
        build_installer(clean=not args.incremental)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
