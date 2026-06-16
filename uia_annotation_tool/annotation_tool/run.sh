#!/usr/bin/env bash
# UIA Annotation Tool 실행 스크립트 (Linux / macOS)
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# 가상환경 사용 (있으면)
if [ -d "venv" ]; then
  source venv/bin/activate
fi

# macOS: XDG_RUNTIME_DIR 없을 때 경고 방지
export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/tmp/runtime-$(id -u)}"
mkdir -p "$XDG_RUNTIME_DIR"

python main.py
