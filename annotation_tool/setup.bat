@echo off
REM UIA Annotation Tool — Windows 환경 설정 스크립트
echo === UIA Annotation Tool Setup ===

where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python 3.10+ 이 필요합니다. https://www.python.org 에서 설치하세요.
    pause
    exit /b 1
)

python --version

REM 가상환경 생성
if not exist "venv" (
    echo 가상환경 생성 중...
    python -m venv venv
)

REM 활성화 & 설치
call venv\Scripts\activate.bat
echo 패키지 설치 중...
pip install --upgrade pip -q
pip install -r requirements.txt -q

echo.
echo === 설정 완료 ===
echo.
echo config.json 에서 데이터 경로를 설정한 후 run.bat 을 실행하세요.
echo.
pause
