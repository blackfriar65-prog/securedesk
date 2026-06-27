# Build with: pyinstaller packaging/pyinstaller/securedesk.spec

from pathlib import Path


project_root = Path.cwd()
web_assets = project_root / "securedesk" / "web"

a = Analysis(
    ["scripts/securedesk_desktop.py"],
    pathex=[str(project_root)],
    binaries=[],
    datas=[(str(web_assets), "securedesk/web")],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="SecureDesk",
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
