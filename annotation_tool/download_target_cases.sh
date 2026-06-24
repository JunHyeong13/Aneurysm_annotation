#!/usr/bin/env bash
# ============================================================
# UIA Annotation Tool — 대상 케이스 다운로드 스크립트
# 대상: L-Pcom(30), R-Pcom(20), R-PCA(4), L-PCA(3) 포함 케이스
# 총 48개 케이스
# ============================================================
# 사용법:
#   chmod +x download_target_cases.sh
#   ./download_target_cases.sh <서버주소> [사용자명]
#
# 예시:
#   ./download_target_cases.sh 192.168.1.100 jhcho
#   ./download_target_cases.sh myserver.example.com
# ============================================================

set -e

SERVER="${1:?'[오류] 서버 주소를 첫 번째 인자로 지정하세요. 예: ./download_target_cases.sh 192.168.1.100 jhcho'}"
USER="${2:-$(whoami)}"

REMOTE_INPUT_DIR="/data000/jhcho_JLK_UIA/test_outputs/no_gt_296_pssh_inference/linked_inputs"
REMOTE_SEG_DIR="/data000/jhcho_JLK_UIA/test_outputs/no_gt_296_pssh_inference/segmentation_results"

LOCAL_INPUT_DIR="./data/linked_inputs"
LOCAL_SEG_DIR="./data/segmentation_results"

mkdir -p "$LOCAL_INPUT_DIR" "$LOCAL_SEG_DIR"

# 대상 케이스 목록 (48개)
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

TOTAL=${#CASES[@]}
echo "=== 다운로드 시작: ${USER}@${SERVER} ==="
echo "대상 케이스: ${TOTAL}개"
echo ""

DONE=0
FAIL=0
FAIL_CASES=()

for CASE in "${CASES[@]}"; do
  IDX=$((DONE + FAIL + 1))
  printf "[%2d/%d] %s ... " "$IDX" "$TOTAL" "$CASE"

  # 1) 원본 이미지
  INPUT_FILE="${CASE}_0000.nii.gz"
  if [ ! -f "${LOCAL_INPUT_DIR}/${INPUT_FILE}" ]; then
    scp -q "${USER}@${SERVER}:${REMOTE_INPUT_DIR}/${INPUT_FILE}" \
           "${LOCAL_INPUT_DIR}/" 2>/dev/null || {
      echo "FAIL (input)"
      FAIL=$((FAIL + 1))
      FAIL_CASES+=("$CASE")
      continue
    }
  fi

  # 2) 세그멘테이션 결과 폴더
  if [ ! -d "${LOCAL_SEG_DIR}/${CASE}" ]; then
    scp -q -r "${USER}@${SERVER}:${REMOTE_SEG_DIR}/${CASE}" \
              "${LOCAL_SEG_DIR}/" 2>/dev/null || {
      echo "FAIL (seg)"
      FAIL=$((FAIL + 1))
      FAIL_CASES+=("$CASE")
      continue
    }
  fi

  echo "OK"
  DONE=$((DONE + 1))
done

echo ""
echo "=== 완료 ==="
echo "성공: ${DONE}개 / 실패: ${FAIL}개"

if [ ${#FAIL_CASES[@]} -gt 0 ]; then
  echo "실패한 케이스: ${FAIL_CASES[*]}"
fi

echo ""
echo "다운로드 위치:"
echo "  원본 이미지:        ${LOCAL_INPUT_DIR}/"
echo "  세그멘테이션 결과:  ${LOCAL_SEG_DIR}/"
echo ""
echo "config.json 을 아래와 같이 설정하세요:"
cat <<'EOF'
{
  "input_dir": "./data/linked_inputs",
  "seg_dir":   "./data/segmentation_results",
  "anno_dir":  "./annotation_results"
}
EOF
