# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_all

# Collect everything for the "difficult" packages that use dynamic imports or binaries
cv2_datas, cv2_binaries, cv2_hiddenimports = collect_all('cv2')
fido2_datas, fido2_binaries, fido2_hiddenimports = collect_all('fido2')
passlib_datas, passlib_binaries, passlib_hiddenimports = collect_all('passlib')
bcrypt_datas, bcrypt_binaries, bcrypt_hiddenimports = collect_all('bcrypt')

# Define your application's specific data files
app_datas = [
	('assets', 'assets'), 
	('bin', 'bin'), 
	('index.html', '.')
]

a = Analysis(
	['main.py'],
	pathex=[],
	binaries=cv2_binaries + fido2_binaries + passlib_binaries + bcrypt_binaries, 
	datas=app_datas + cv2_datas + fido2_datas + passlib_datas + bcrypt_datas, 
	hiddenimports=cv2_hiddenimports + fido2_hiddenimports + passlib_hiddenimports + bcrypt_hiddenimports + ['cv2'], 
	hookspath=[],
	hooksconfig={},
	runtime_hooks=['runtime_hook.py'],
	excludes=[],
	noarchive=False,
	optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
	pyz,
	a.scripts,
	a.binaries,
	a.zipfiles,
	a.datas,
	[],
	name='main',
	debug=False,
	bootloader_ignore_signals=False,
	strip=False,
	upx=True,
	upx_exclude=[],
	runtime_tmpdir=None,
	console=False,
	disable_windowed_traceback=False,
	argv_emulation=False,
	target_arch=None,
	codesign_identity=None,
	entitlements_file=None,
)
