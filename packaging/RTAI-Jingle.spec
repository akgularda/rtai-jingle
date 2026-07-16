# -*- mode: python ; coding: utf-8 -*-

from pathlib import Path

from PyInstaller.utils.hooks import collect_all, collect_data_files, collect_submodules


ROOT = Path(SPECPATH).resolve().parent

qwen_datas, qwen_binaries, qwen_hidden = collect_all("qwen_tts")
transformers_datas = collect_data_files("transformers")

a = Analysis(
    [str(ROOT / "src" / "rtai_jingle" / "app.py")],
    pathex=[str(ROOT / "src")],
    binaries=qwen_binaries,
    datas=[
        (str(ROOT / "assets"), "assets"),
        (str(ROOT / "src" / "rtai_jingle" / "styles.qss"), "src/rtai_jingle"),
    ]
    + qwen_datas
    + transformers_datas,
    hiddenimports=qwen_hidden
    + collect_submodules("qwen_tts")
    + [
        "huggingface_hub",
        "numpy",
        "soundfile",
        "torch",
        "transformers",
        "transformers.models.qwen3",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "IPython",
        "jupyter",
        "matplotlib",
        "pytest",
        "tkinter",
    ],
    noarchive=False,
    optimize=1,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="RTAI Jingle",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ROOT / "assets" / "branding" / "rtai.ico"),
    version=str(ROOT / "packaging" / "version_info.txt"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="RTAI Jingle",
)
