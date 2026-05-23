# -*- mode: python ; coding: utf-8 -*-

import os

# Adiciona o tesseract e dylibs empacotados ao MEIPASS
added_datas = []
if os.path.exists('tesseract_bin'):
    added_datas.append(('tesseract_bin', 'tesseract_bin'))

a = Analysis(
    ['preprocessar_gui.py'],
    pathex=[],
    binaries=[],
    datas=added_datas,
    hiddenimports=['tkinterdnd2'],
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
    [],
    exclude_binaries=True,
    name='preprocessar_gui',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=True, # Importante no Mac para capturar eventos de arquivo
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='preprocessar_gui',
)

app = BUNDLE(
    coll,
    name='preprocessar_gui.app',
    icon=None, # Substituir por 'icone.icns' se tiver
    bundle_identifier='br.jus.tjce.preprocessador',
)
