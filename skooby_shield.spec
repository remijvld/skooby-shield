# -*- mode: python ; coding: utf-8 -*-
# Skooby Shield - Specification PyInstaller
# Construit un executable Windows en mode "onedir" (un dossier contenant
# l'exe + ses dependances), plus simple et plus fiable a installer/mettre a
# jour qu'un "onefile", et c'est ce que l'installateur Inno Setup attend.

import os

block_cipher = None
project_root = os.path.abspath(os.path.dirname(SPEC))

a = Analysis(
    [os.path.join(project_root, "app", "main.py")],
    pathex=[project_root],
    binaries=[],
    datas=[
        (os.path.join(project_root, "app", "resources"), "app/resources"),
        (os.path.join(project_root, "app", "data"), "app/data"),
    ],
    hiddenimports=[
        "psutil",
        "watchdog",
        "watchdog.observers",
        "watchdog.observers.polling",
    ],
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="SkoobyShield",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    icon=os.path.join(project_root, "app", "resources", "icon.ico"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="SkoobyShield",
)
