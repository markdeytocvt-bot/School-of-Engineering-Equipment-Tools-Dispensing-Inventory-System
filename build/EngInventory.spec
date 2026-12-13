# Run PyInstaller from the project root with this spec.
from pathlib import Path
root=Path(SPECPATH).parent
analysis=Analysis([str(root/'src/main.py')],pathex=[str(root/'src')],binaries=[],datas=[(str(root/'src/db/schema.sql'),'db'),(str(root/'assets/icons/app.ico'),'assets/icons')],hiddenimports=[],hookspath=[],runtime_hooks=[],excludes=[],noarchive=False)
pyz=PYZ(analysis.pure)
exe=EXE(pyz,analysis.scripts,[],exclude_binaries=True,name='EngInventory',debug=False,bootloader_ignore_signals=False,strip=False,upx=False,console=False,icon=str(root/'assets/icons/app.ico'))
coll=COLLECT(exe,analysis.binaries,analysis.datas,strip=False,upx=False,name='EngInventory')
