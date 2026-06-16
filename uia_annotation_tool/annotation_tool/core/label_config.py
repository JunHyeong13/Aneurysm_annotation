"""
UIA 세그멘테이션 레이블 정의.
full_seg_img.nii.gz 의 레이블 번호와 동일한 체계를 사용.
"""

from __future__ import annotations

# (R, G, B) 0~255
LABEL_CONFIG: dict[int, dict] = {
    0:  {"name": "background",      "color": (0,   0,   0),   "visible": False},
    1:  {"name": "vessel",          "color": (255, 80,  80),   "visible": True},
    2:  {"name": "ICA",             "color": (80,  200, 80),   "visible": True},
    3:  {"name": "MCA",             "color": (80,  80,  255),  "visible": True},
    4:  {"name": "ACA",             "color": (255, 200, 0),    "visible": True},
    5:  {"name": "PCA",             "color": (0,   200, 255),  "visible": True},
    6:  {"name": "BA",              "color": (200, 0,   255),  "visible": True},
    7:  {"name": "VA",              "color": (255, 130, 0),    "visible": True},
    8:  {"name": "PCOM",            "color": (0,   255, 180),  "visible": True},
    9:  {"name": "ACOM",            "color": (180, 255, 0),    "visible": True},
    10: {"name": "other_vessel",    "color": (200, 200, 200),  "visible": True},
    11: {"name": "UIA",             "color": (255, 255, 0),    "visible": True},
    12: {"name": "UIA_uncertain",   "color": (255, 160, 50),   "visible": True},
}


def get_napari_colormap() -> dict[int, tuple[float, float, float, float]]:
    """napari Labels layer 에 전달할 color dict 반환 (RGBA 0~1)."""
    cmap = {}
    for label_id, cfg in LABEL_CONFIG.items():
        r, g, b = cfg["color"]
        cmap[label_id] = (r / 255.0, g / 255.0, b / 255.0, 0.7)
    return cmap


def label_name(label_id: int) -> str:
    if label_id in LABEL_CONFIG:
        return LABEL_CONFIG[label_id]["name"]
    return f"label_{label_id}"


def label_color_hex(label_id: int) -> str:
    if label_id in LABEL_CONFIG:
        r, g, b = LABEL_CONFIG[label_id]["color"]
        return f"#{r:02X}{g:02X}{b:02X}"
    return "#FFFFFF"
