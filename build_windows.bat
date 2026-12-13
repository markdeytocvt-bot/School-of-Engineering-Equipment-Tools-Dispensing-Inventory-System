
@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Virtual environment not found.
    exit /b 1
)

call .venv\Scripts\activate.bat

echo Running automated tests...
python -m unittest discover -s tests -v || exit /b 1

echo Building standalone application...
python -m PyInstaller --noconfirm --distpath dist --workpath .build-work build\EngInventory.spec || exit /b 1

set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"

if not exist "%ISCC%" (
    echo Inno Setup 6 compiler not found.
    exit /b 1
)

echo Creating Windows installer...
"%ISCC%" build\installer.iss || exit /b 1

echo.
echo Installer created successfully in dist\installer.
endlocal
