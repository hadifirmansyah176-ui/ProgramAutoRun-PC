@echo off
cd /d "%~dp0"
python -m pip install --upgrade pip pyinstaller
pyinstaller --noconfirm --onefile --windowed --icon="assets/app_icon.ico" --name "ProgramAutoRun" program_auto_run.py
pyinstaller --noconfirm --onefile --windowed --uac-admin --icon="assets/app_icon.ico" --add-data "dist/ProgramAutoRun.exe;." --name "ProgramAutoRun-AnimatedSetup-v3.7" animated_installer.py
echo.
echo Selesai! File EXE & Animated Installer ada di folder dist\
pause
