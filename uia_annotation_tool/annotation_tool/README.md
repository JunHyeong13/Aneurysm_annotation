# UIA Annotation Tool

napari 기반 뇌혈관 UIA(Unruptured Intracranial Aneurysm) Ground Truth 레이블 생성 도구.

---

## 데이터 구조 (필수)

로컬에 아래 두 폴더가 있어야 합니다.

```
데이터 루트/
├── linked_inputs/
│   ├── JBA_0001_0000.nii.gz   ← 원본 MRA 이미지
│   ├── JBA_0002_0000.nii.gz
│   └── ...
└── segmentation_results/
    ├── JBA_0001/
    │   ├── full_seg_img.nii.gz      ← 다중 레이블 세그멘테이션
    │   ├── pseudo_uia_mask_pls.nii.gz
    │   └── vessel_mask_pls.nii.gz
    ├── JBA_0002/
    └── ...
```

서버에서 로컬로 복사하는 예시 (scp):
```bash
scp -r user@server:/data000/jhcho_JLK_UIA/test_outputs/no_gt_296_pssh_inference/linked_inputs ./
scp -r user@server:/data000/jhcho_JLK_UIA/test_outputs/no_gt_296_pssh_inference/segmentation_results ./
```

---

## 요구 사항

| 항목 | 버전 |
|------|------|
| Python | 3.10 이상 |
| OS | Windows 10/11 · macOS 12+ · Linux (X11 or Wayland) |
| GPU | 불필요 (CPU 전용) |
| RAM | 케이스당 ~2 GB 권장 (576×576×175 float32) |

---

## 설치 및 실행

### Linux / macOS

```bash
# 1. 설치 (최초 1회)
chmod +x setup.sh run.sh
./setup.sh

# 2. config.json 수정 (아래 참조)

# 3. 실행
./run.sh
```

### Windows

```bat
:: 1. 설치 (최초 1회) — setup.bat 더블클릭 또는:
setup.bat

:: 2. config.json 수정 (아래 참조)

:: 3. 실행
run.bat
```

---

## config.json 설정

`config.json` 파일을 열고 로컬 경로로 수정합니다.

```json
{
  "input_dir": "C:/data/linked_inputs",
  "seg_dir":   "C:/data/segmentation_results",
  "anno_dir":  "./annotation_results"
}
```

- `input_dir` — `JBA_XXXX_0000.nii.gz` 파일들이 있는 폴더
- `seg_dir`   — 각 케이스별 세그멘테이션 결과 폴더
- `anno_dir`  — GT 어노테이션 저장 위치 (자동 생성됨)

> Windows 경로는 `C:/Users/...` 또는 `C:\\Users\\...` 모두 가능합니다.

---

## 화면 구성

```
┌──────────────────┬────────────────────────────┬─────────────────────┐
│  [왼쪽] 케이스   │   napari 메인 뷰어          │  [오른쪽] 레이블    │
│  목록 / 검색     │   · Axial / Coronal /       │  팔레트             │
│                  │     Sagittal 동기화 슬라이스 │                     │
│  ✓ JBA_0001      │   · 클릭+드래그 = 브러시    │  [오른쪽] 컨트롤   │
│  ○ JBA_0002      │   · Shift+클릭 = 지우개     │  Save / Done        │
│  ...             │   · F = Flood fill          │  Prev / Next        │
└──────────────────┴────────────────────────────┴─────────────────────┘
```

---

## 단축키

| 키 | 동작 |
|----|------|
| `S` | GT 저장 |
| `D` | 완료 마킹 + 다음 케이스 이동 |
| `N` | 다음 케이스 |
| `P` | 이전 케이스 |
| `0`~`9` | 레이블 번호 선택 |
| `Z` | 실행 취소 (napari 기본) |
| `Shift+Z` | 재실행 (napari 기본) |
| `E` | 지우개 모드 전환 (napari 기본) |
| `F` | Flood fill (napari 기본) |

---

## 레이블 정의

| 번호 | 이름 | 색상 |
|------|------|------|
| 0 | background | 검정 |
| 1 | vessel | 빨강 |
| 2 | ICA | 초록 |
| 3 | MCA | 파랑 |
| 4 | ACA | 노랑 |
| 5 | PCA | 하늘 |
| 6 | BA | 보라 |
| 7 | VA | 주황 |
| 8 | PCOM | 민트 |
| 9 | ACOM | 연두 |
| 10 | other_vessel | 회색 |
| **11** | **UIA** | **노란색 (밝음)** |
| 12 | UIA_uncertain | 주황 |

---

## 저장 위치

- GT 레이블: `annotation_results/JBA_XXXX/gt_label.nii.gz`
- 진행 상황: `annotation_progress.json`

케이스 전환 시 자동 저장됩니다.

---

## 문제 해결

### `No module named 'napari'`
```bash
pip install napari PyQt5
```

### Linux에서 실행 안 됨 (No display)
```bash
# X11 포워딩 사용 시
ssh -X user@server
# 또는 DISPLAY 변수 설정
export DISPLAY=:0
```

### Windows에서 Qt 오류
Python 공식 사이트(python.org)에서 3.10~3.12 버전 설치 후 재시도.
Microsoft Store 버전의 Python은 권장하지 않습니다.

### macOS에서 `_tkinter` 오류
brew로 설치한 Python 사용 권장:
```bash
brew install python@3.11
```
