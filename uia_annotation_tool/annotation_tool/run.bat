@echo off
REM UIA Annotation Tool 실행 스크립트 (Windows)
cd /d "%~dp0"

if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
)

python main.py
pause
