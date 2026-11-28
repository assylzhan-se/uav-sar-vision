import numpy as np
import pytest

from sar_vision.detection import models
from sar_vision.detection.detector import load_image


def test_registry_and_paths(tmp_path, monkeypatch):
    monkeypatch.setenv("SAR_MODELS_DIR", str(tmp_path))
    assert set(models.MODELS) == {"sar-rgb", "sar-thermal", "coco"}
    assert models.weights_path("coco") == "yolov8s.pt"          # downloaded by ultralytics
    with pytest.raises(FileNotFoundError):
        models.weights_path("sar-rgb")
    (tmp_path / "sar_rgb_v1.pt").write_bytes(b"x")
    assert models.weights_path("sar-rgb").endswith("sar_rgb_v1.pt")
    assert models.is_available("sar-rgb") and not models.is_available("sar-thermal")
    with pytest.raises(ValueError):
        models.weights_path("yolo99")


def test_thermal_frames_are_recognised():
    grey = np.random.default_rng(0).integers(0, 255, (120, 160), dtype=np.uint8)
    assert models.is_thermal(grey)
    assert models.is_thermal(np.repeat(grey[:, :, None], 3, axis=2))
    colour = np.random.default_rng(1).integers(0, 255, (120, 160, 3), dtype=np.uint8)
    assert not models.is_thermal(colour)
    assert load_image(grey).shape == (120, 160, 3)


def test_auto_choice(tmp_path, monkeypatch):
    monkeypatch.setenv("SAR_MODELS_DIR", str(tmp_path))
    grey = np.zeros((50, 50, 3), np.uint8)
    colour = np.zeros((50, 50, 3), np.uint8); colour[..., 2] = 200
    assert models.choose_model("auto", colour) == "coco"           # nothing trained yet
    (tmp_path / "sar_rgb_v1.pt").write_bytes(b"x")
    (tmp_path / "sar_thermal_v1.pt").write_bytes(b"x")
    assert models.choose_model("auto", colour) == "sar-rgb"
    assert models.choose_model("auto", grey) == "sar-thermal"
    assert models.choose_model("coco", grey) == "coco"
    with pytest.raises(ValueError):
        models.choose_model("best")


def test_thermal_model_keeps_native_resolution():
    assert models.effective_mode("sar-thermal", "accurate") == "fast"
    assert models.effective_mode("sar-rgb", "accurate") == "accurate"
    assert models.effective_mode("coco", "balanced") == "balanced"
