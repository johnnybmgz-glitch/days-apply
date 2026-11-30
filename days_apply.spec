# PyInstaller spec file for Days Apply.
#
# This CANNOT be run from Linux/macOS to produce a Windows .exe --
# PyInstaller is not a cross-compiler, it always builds for the OS
# it is currently running on. Run this ON Windows, with:
#
#   pip install pyinstaller PySide6
#   pyinstaller days_apply.spec
#
# This is "onedir" mode: the output is dist/DaysApply/, a folder
# containing DaysApply.exe plus its supporting files, already
# unpacked. That's what makes it launch quickly every time -- the
# alternative "onefile" mode (a single .exe) has to re-extract
# everything from scratch on every single launch, which made it
# noticeably slower to open. build_exe.bat zips this folder up
# automatically afterwards, with a small launcher included at the
# top level, so there is still just one file to share and one extra
# click (not several) for whoever receives it.

from PyInstaller.utils.hooks import collect_all

datas = [('static', 'static')]
binaries = []
hiddenimports = ['pypdf', 'docx']

for pkg in ('PySide6',):
    pkg_datas, pkg_binaries, pkg_hiddenimports = collect_all(pkg)
    datas += pkg_datas
    binaries += pkg_binaries
    hiddenimports += pkg_hiddenimports

a = Analysis(
    ['app.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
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
    [],
    exclude_binaries=True,
    name='DaysApply',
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
    icon='static/logo.ico',
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='DaysApply',
)
