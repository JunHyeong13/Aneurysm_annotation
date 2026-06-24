#!/usr/bin/env bash
# ============================================================
# UIA Annotation Tool — rsync 기반 다운로드 (재시작 안전)
# rsync 가 없으면 download_target_cases.sh (scp 버전) 사용
# ============================================================
# 사용법:
#   chmod +x download_target_cases_rsync.sh
#   ./download_target_cases_rsync.sh <서버주소> [사용자명]
#
# 예시:
#   ./download_target_cases_rsync.sh 192.168.1.100 jhcho
# ============================================================

set -e

SERVER="${1:?'[오류] 서버 주소를 인자로 지정하세요.'}"
USER="${2:-$(whoami)}"

REMOTE_INPUT_DIR="/data000/jhcho_JLK_UIA/test_outputs/no_gt_296_pssh_inference/linked_inputs"
REMOTE_SEG_DIR="/data000/jhcho_JLK_UIA/test_outputs/no_gt_296_pssh_inference/segmentation_results"

LOCAL_INPUT_DIR="./data/linked_inputs"
LOCAL_SEG_DIR="./data/segmentation_results"

mkdir -p "$LOCAL_INPUT_DIR" "$LOCAL_SEG_DIR"

CASES=(
  JBA_0003 JBA_0005 JBA_0006 JBA_0014 JBA_0017
  JBA_0020 JBA_0024 JBA_0025 JBA_0029 JBA_0037
  JBA_0046 JBA_0047 JBA_0048 JBA_0052 JBA_0065
  JBA_0071 JBA_0082 JBA_0083 JBA_0084 JBA_0085
  JBA_0086 JBA_0090 JBA_0097 JBA_0098 JBA_0105
  JBA_0119 JBA_0127 JBA_0141 JBA_0144 JBA_0162
  JBA_0165 JBA_0172 JBA_0176 JBA_0178 JBA_0191
  JBA_0199 JBA_0205 JBA_0300 JBA_0307 JBA_0308
  JBA_0311 JBA_0313 JBA_0320 JBA_0328 JBA_1445
  JBA_1471 JBA_1935 JBA_1962
)

echo "=== rsync 다운로드 시작: ${USER}@${SERVER} ==="
echo "대상 케이스: ${#CASES[@]}개"
echo ""

# rsync include/exclude 필터 파일 생성
FILTER_FILE=$(mktemp)
trap "rm -f $FILTER_FILE" EXIT

for CASE in "${CASES[@]}"; do
  echo "+ ${CASE}_0000.nii.gz" >> "$FILTER_FILE"
done
echo "- *" >> "$FILTER_FILE"

# 1) 원본 이미지 일괄 다운로드
echo "[1/2] 원본 이미지 다운로드 중..."
rsync -avz --progress \
  --include-from="$FILTER_FILE" \
  "${USER}@${SERVER}:${REMOTE_INPUT_DIR}/" \
  "${LOCAL_INPUT_DIR}/"

echo ""
echo "[2/2] 세그멘테이션 결과 다운로드 중..."
for CASE in "${CASES[@]}"; do
  printf "  %-15s ... " "$CASE"
  rsync -az --progress \
    "${USER}@${SERVER}:${REMOTE_SEG_DIR}/${CASE}/" \
    "${LOCAL_SEG_DIR}/${CASE}/" \
    --exclude="*.bak" --exclude="*.bak2" 2>/dev/null && echo "OK" || echo "FAIL"
done

echo ""
echo "=== 완료 ==="
echo "원본 이미지:       ${LOCAL_INPUT_DIR}/ ($(ls ${LOCAL_INPUT_DIR}/*.nii.gz 2>/dev/null | wc -l)개)"
echo "세그멘테이션:      ${LOCAL_SEG_DIR}/ ($(ls -d ${LOCAL_SEG_DIR}/JBA_* 2>/dev/null | wc -l)개)"
