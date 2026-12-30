@echo off
cd /d "%~dp0"
python -m pip install --upgrade pip pyinstaller
pyinstaller --noconfirm --onefile --windowed --name "ProgramAutoRun" program_auto_run.py
echo.
echo Selesai! File EXE ada di folder: dist\ProgramAutoRun.exe
pause
