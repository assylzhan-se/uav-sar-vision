"""Registry of detection models (owner: Shalmanov Assylzhan).

    sar-rgb      YOLOv8s fine-tuned on VisDrone people (ordinary camera)   models/sar_rgb_v1.pt
                 + the COCO model in an ensemble: fine-tuned finds small people seen from a drone,
                 COCO finds large close people it "forgot"; boxes are merged (merge_detections)
    sar-thermal  YOLOv8n trained on HIT-UAV people (thermal camera)        models/sar_thermal_v1.pt
    coco         YOLOv8s pretrained on COCO, baseline B1 (for comparison)  yolov8s.pt (auto download)

"auto" chooses sar-thermal for grey (single-channel) thermal frames, otherwise sar-rgb.
Weights live in models/ (see models/README.md). Another folder: SAR_MODELS_DIR=...
"""
from __future__ import annotations

import os
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[3]

MODELS: dict[str, dict] = {
    "sar-rgb": {"weights": "sar_rgb_v1.pt", "camera": "rgb",
                "title": "SAR-RGB v1 (дообученная на VisDrone + базовая)",
                # measured on docs/test-views.json: the ensemble beats both models alone on
                # oblique and side views and keeps large close people (docs/results-v1.md)
                "ensemble": ["coco"]},
    "sar-thermal": {"weights": "sar_thermal_v1.pt", "camera": "thermal",
                    "title": "SAR-Thermal v1 (тепловизор, HIT-UAV)",
                    # thermal frames are 640x512: native 640 px is best, upscaling hurts
                    # (HIT-UAV test: recall 0.87 at 640 px vs 0.73 at 1280 px, docs/results-v1.md)
                    "fixed_mode": "fast"},
    "coco": {"weights": "yolov8s.pt", "camera": "rgb",
             "title": "YOLOv8s COCO (базовая, без дообучения)"},
}
DEFAULT_MODEL = "sar-rgb"


def models_dir() -> Path:
    return Path(os.environ.get("SAR_MODELS_DIR", REPO_ROOT / "models"))


def weights_path(name: str) -> str:
    """Path of the weights file. 'coco' weights are downloaded by ultralytics if missing."""
    if name not in MODELS:
        raise ValueError(f"unknown model {name!r}, expected one of {list(MODELS)}")
    if name == "coco":
        local = models_dir() / MODELS[name]["weights"]
        return str(local) if local.exists() else MODELS[name]["weights"]
    path = models_dir() / MODELS[name]["weights"]
    if not path.exists():
        raise FileNotFoundError(f"weights of model {name!r} not found: {path}. "
                                "Copy them into models/ (see models/README.md).")
    return str(path)


def effective_mode(name: str, mode: str) -> str:
    """Mode a model really runs in: the thermal model always uses its native 640 px."""
    return MODELS.get(name, {}).get("fixed_mode", mode)


def build_detector(name: str, mode: str, conf: float, **kwargs):
    """PersonDetector for a model name, with its ensemble partners and its fixed mode."""
    from .detector import PersonDetector
    extra = [weights_path(m) for m in MODELS[name].get("ensemble", [])]
    return PersonDetector.from_mode(effective_mode(name, mode), weights=weights_path(name),
                                    conf=conf, extra_weights=extra, **kwargs)


def is_available(name: str) -> bool:
    try:
        weights_path(name)
        return True
    except (FileNotFoundError, ValueError):
        return False


def is_thermal(img: np.ndarray, tol: float = 4.0) -> bool:
    """Thermal cameras give grey frames: the three colour channels are (almost) equal."""
    if img.ndim == 2:
        return True
    small = img[:: max(1, img.shape[0] // 64), :: max(1, img.shape[1] // 64)].astype(np.int16)
    diff = np.abs(small[..., 0] - small[..., 1]).mean() + np.abs(small[..., 1] - small[..., 2]).mean()
    return diff / 2 < tol


def choose_model(name: str, img: np.ndarray | None = None) -> str:
    """Resolve 'auto' into a concrete model name; other names are returned unchanged."""
    if name != "auto":
        if name not in MODELS:
            raise ValueError(f"model must be 'auto' or one of {list(MODELS)}")
        return name
    if img is not None and is_thermal(img) and is_available("sar-thermal"):
        return "sar-thermal"
    return "sar-rgb" if is_available("sar-rgb") else "coco"
