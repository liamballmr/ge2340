# -*- mode: python ; coding: utf-8 -*-

from pathlib import Path
import pikepdf

project_dir = Path(SPECPATH)
pikepdf_libs_dir = Path(pikepdf.__file__).resolve().parent.parent / "pikepdf.libs"
pikepdf_binaries = (
    [(str(path), "pikepdf.libs") for path in pikepdf_libs_dir.iterdir() if path.is_file()]
    if pikepdf_libs_dir.exists()
    else []
)

a = Analysis(
    [str(project_dir / "main.py")],
    pathex=[str(project_dir)],
    binaries=pikepdf_binaries,
    datas=[
        (str(project_dir / "question.md"), "."),
        (str(project_dir / "reference"), "reference"),
    ],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="StudentMentalHealthCheckin",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
