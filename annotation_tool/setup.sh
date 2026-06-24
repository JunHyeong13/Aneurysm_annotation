#!/usr/bin/env bash
# UIA Annotation Tool — Linux / macOS 환경 설정 스크립트
set -e

echo "=== UIA Annotation Tool Setup ==="

# Python 버전 확인
PYTHON=$(command -v python3 || command -v python)
if [ -z "$PYTHON" ]; then
  echo "[ERROR] Python 3.10+ 이 필요합니다."
  exit 1
fi

PY_VER=$($PYTHON -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
echo "Python: $PY_VER ($PYTHON)"

# 가상환경 생성 (없으면)
if [ ! -d "venv" ]; then
  echo "가상환경 생성 중..."
  $PYTHON -m venv venv
fi

# 활성화 & 설치
source venv/bin/activate
echo "패키지 설치 중..."
pip install --upgrade pip -q
pip install -r requirements.txt -q

echo ""
echo "=== 설정 완료 ==="
echo ""
echo "다음으로 config.json 에서 데이터 경로를 설정하세요:"
echo "  input_dir : 원본 NIfTI 파일 폴더 (*_0000.nii.gz)"
echo "  seg_dir   : segmentation_results 폴더"
echo "  anno_dir  : GT 저장 폴더 (기본: ./annotation_results)"
echo ""
echo "실행:"
echo "  ./run.sh"
