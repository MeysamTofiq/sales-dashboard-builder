# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path

root = Path(SPECPATH)

a = Analysis(
    [str(root / 'app.py')],
    pathex=[str(root)],
    binaries=[],
    datas=[(str(root / 'template.html'), '.'), (str(root / 'assets'), 'assets')],
    hiddenimports=['openpyxl', 'xlrd', 'jdatetime', 'PyQt5.QtSvg'],
    hookspath=[],
    runtime_hooks=[],
    excludes=[
        'matplotlib', 'scipy', 'torch', 'tensorflow', 'IPython', 'notebook',
        'pytest', 'tkinter', 'PyQt6', 'PySide2', 'PySide6', 'PIL',
    ],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, a.binaries, a.datas,
    [],
    name='SalesDashboard-v2.1',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    icon=str(root / 'assets' / 'app.ico'),
)
