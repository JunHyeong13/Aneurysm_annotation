# Aneurysm Annotation Tool

뇌혈관 MRA 영상과 사전 생성된 혈관·동맥류 분할 결과를 함께 확인하면서, 비파열성 두개내 동맥류(UIA)의 Ground Truth 레이블을 작성하고 관리하는 napari 기반 데스크톱 도구입니다.

이 저장소는 모델을 학습하거나 추론하는 프로젝트가 아니라, 외부 모델이 생성한 세그멘테이션을 참고하여 의료영상 주석을 검수·수정하고 NIfTI 형식으로 저장하는 작업 흐름에 초점을 둡니다.

## 주요 기능

- NIfTI(`*_0000.nii.gz`) 및 DICOM 시리즈 자동 탐색·로딩
- 원본 MRA, 전체 혈관 분할, UIA 후보 마스크, 혈관 마스크를 독립 레이어로 표시
- 2D/3D 보기와 napari 편집 도구를 이용한 다중 레이블 GT 작성
- 혈관 구조 10종, UIA, 불확실 UIA를 포함한 0~12번 레이블 팔레트 제공
- 케이스 검색, 진행 상태 필터, 이전·다음 이동 및 마지막 작업 케이스 복원
- 저장·완료 상태를 JSON으로 관리하고 케이스 전환 시 작성 중인 GT 자동 저장
- 원본 영상의 affine, header, voxel spacing을 유지한 `gt_label.nii.gz` 출력
- Excel 판독 정보를 주석 대상 CSV로 변환하고 지정 증례를 SCP/rsync로 내려받는 보조 스크립트 제공

## 처리 흐름

1. `config.json`에서 원본 영상, 세그멘테이션 결과, 주석 저장 경로를 지정합니다.
2. 입력 폴더의 NIfTI 파일 또는 DICOM 폴더와 세그멘테이션 케이스를 탐색합니다.
3. 원본 MRA와 사용 가능한 참조 세그멘테이션을 napari 레이어로 불러옵니다.
4. 작업자는 레이블 팔레트와 브러시·지우개·채우기 도구로 GT를 작성합니다.
5. 저장 시 원본 공간 정보를 유지한 NIfTI 파일과 케이스별 진행 상태를 기록합니다.

## 프로젝트 구조

| 경로 | 역할 |
|---|---|
| `annotation_tool/main.py` | napari 뷰어, 레이어 구성, 단축키, 저장 및 케이스 이동을 연결하는 실행 진입점 |
| `annotation_tool/core/data_loader.py` | 설정 로딩, 케이스 탐색, NIfTI/DICOM 입력, 세그멘테이션·GT 입출력 |
| `annotation_tool/core/label_config.py` | 0~12번 레이블 이름, 색상, napari 컬러맵 정의 |
| `annotation_tool/core/progress_tracker.py` | `pending`, `saved`, `done` 상태와 마지막 작업 케이스를 JSON으로 관리 |
| `annotation_tool/core/target_case_extractor.py` | Excel 판독·AI 위치 정보를 정규화하여 대상 증례 CSV 생성 |
| `annotation_tool/widgets/case_browser.py` | 케이스 검색, 상태 필터, 진행 통계 및 케이스 선택 UI |
| `annotation_tool/widgets/label_panel.py` | 레이블 선택 팔레트와 활성 레이블 표시 UI |
| `annotation_tool/widgets/controls.py` | 저장, 완료, 이동, 초기화 및 참조 레이어 표시 제어 UI |
| `annotation_tool/export_target_cases.py` | 대상 증례 추출 스크립트 실행 진입점 |
| `annotation_tool/download_target_cases*.sh` | 지정된 증례의 원본·세그멘테이션 데이터를 SCP 또는 rsync로 전송 |
| `annotation_tool/tests/` | 데이터 로딩, 화면 제어, 편집 차원 동기화, 대상 증례 변환 단위 테스트 |

## 입력 데이터 구조

```text
data/
├── linked_inputs/
│   ├── JBA_0001_0000.nii.gz
│   ├── JBA_0002_0000.nii.gz
│   └── 0006/
│       ├── 0001.dcm
│       └── ...
└── segmentation_results/
    ├── JBA_0001/
    │   ├── full_seg_img.nii.gz
    │   ├── pseudo_uia_mask_pls.nii.gz
    │   └── vessel_mask_pls.nii.gz
    └── JBA_0002/
```

참조 세그멘테이션 세 파일은 선택 입력입니다. 일부 파일이 없더라도 원본 영상은 열리며, 해당 레이어의 제어 항목만 비활성화됩니다.

## 출력

```text
annotation_results/
└── JBA_0001/
    └── gt_label.nii.gz
```

- GT 레이블: `config.json`의 `anno_dir/<case_id>/gt_label.nii.gz`
- 진행 상태: `annotation_tool/annotation_progress.json`
- 대상 증례 목록: `annotation_tool/target_cases_extracted.csv`

## 설치 및 실행

요구 환경은 Python 3.10 이상이며 GPU 없이 CPU에서 실행할 수 있습니다.

### Linux / macOS

```bash
cd annotation_tool
chmod +x setup.sh run.sh
./setup.sh
./run.sh
```

### Windows

```bat
cd annotation_tool
setup.bat
run.bat
```

설치 후 `annotation_tool/config.json`을 실제 데이터 경로에 맞게 수정합니다.

```json
{
  "input_dir": "./data/linked_inputs",
  "seg_dir": "./data/segmentation_results",
  "anno_dir": "./annotation_results"
}
```

상대 경로는 실행 스크립트가 작업 디렉터리를 `annotation_tool/`로 맞추는 것을 기준으로 합니다.

## 주석 레이블

| 번호 | 레이블 | 번호 | 레이블 |
|---:|---|---:|---|
| 0 | background | 7 | VA |
| 1 | vessel | 8 | PCOM |
| 2 | ICA | 9 | ACOM |
| 3 | MCA | 10 | other_vessel |
| 4 | ACA | 11 | UIA |
| 5 | PCA | 12 | UIA_uncertain |
| 6 | BA |  |  |

숫자 단축키는 0~9번 레이블을 선택하며, 10~12번 레이블은 오른쪽 팔레트에서 선택합니다.

## 주요 단축키

| 키 | 동작 |
|---|---|
| `S` | 현재 GT 저장 |
| `D` | 저장 후 완료 처리하고 다음 케이스로 이동 |
| `N` / `P` | 다음 / 이전 케이스 |
| `0`~`9` | 해당 번호 레이블 선택 |
| `Z` / `Shift+Z` | 실행 취소 / 재실행 |
| `E` | 지우개 모드 |
| `F` | Flood fill |

## 대상 증례 추출

`target_case_extractor.py`는 `annotation_tool/` 아래의 Excel 파일 한 개를 읽어 `Sheet1`의 환자 ID, 판독 혈관 위치, AI 일치 위치를 정규화합니다. 환자 ID는 `JBA_0000` 형식으로 맞추고, `Rt`·`Lt` 방향을 `R-`·`L-`로 변환하며, 중복 혈관 표기를 제거합니다.

```bash
cd annotation_tool
python export_target_cases.py
```

이 기능을 사용하려면 민감정보를 제외한 입력 `.xlsx` 파일이 로컬에 있어야 하며, 필요한 열 이름은 `core/target_case_extractor.py`의 `GT_COLUMNS`와 `AI_COLUMNS` 정의를 따라야 합니다.

## 테스트

```bash
cd annotation_tool
python -m unittest discover -s tests
```

GUI 테스트를 디스플레이가 없는 Linux 환경에서 실행할 때는 Qt의 offscreen 설정이 필요할 수 있습니다. 대상 증례 추출 테스트는 현재 모듈 로딩 시 로컬 Excel 파일을 찾으므로, 해당 파일이 없는 환경에서는 별도 준비가 필요합니다.

## 사용 시 주의사항

- 저장소에는 실제 환자 영상과 세그멘테이션 결과가 포함되어 있지 않습니다.
- 참조 마스크는 이 도구에서 생성하지 않으므로 외부 추론 파이프라인에서 미리 준비해야 합니다.
- 다운로드 스크립트의 서버 경로와 48개 대상 증례 목록은 특정 작업 환경에 맞춰져 있으므로 사용 전 수정이 필요합니다.
- 의료영상과 생성된 GT 파일은 기관의 개인정보 보호 및 데이터 반출 정책에 따라 관리해야 합니다.

세부 화면 구성과 문제 해결 방법은 [`annotation_tool/README.md`](annotation_tool/README.md)에서 확인할 수 있습니다.
