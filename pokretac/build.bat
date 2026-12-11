@echo off
REM Pravi DomskiKviz.exe (jedan fajl) u folderu dist\. Pokrenuti na Windowsu iz korena projekta:
REM     pokretac\build.bat
REM Potreban je Python 3.10+ sa python.org (uz njega dolazi tkinter).
setlocal
cd /d "%~dp0\.."

if not exist build-venv (
    python -m venv build-venv || py -3 -m venv build-venv || goto :greska
)
call build-venv\Scripts\activate.bat || goto :greska
python -m pip install --upgrade pip >nul
pip install -r requirements.txt "pyinstaller>=6.11,<7" || goto :greska

pyinstaller --noconfirm --clean --onefile --windowed --name DomskiKviz ^
    --paths . ^
    --add-data "templates;templates" ^
    --add-data "static;static" ^
    --hidden-import app ^
    --hidden-import engineio.async_drivers.threading ^
    pokretac\pokretac.py || goto :greska

echo.
echo Gotovo: dist\DomskiKviz.exe
exit /b 0

:greska
echo.
echo Pravljenje nije uspelo.
exit /b 1
