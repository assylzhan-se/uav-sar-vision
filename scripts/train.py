"""Fine-tune a person detector (owner: Shalmanov Assylzhan).

    # ordinary camera: start from COCO YOLOv8s, VisDrone person tiles
    python scripts/train.py --data datasets/visdrone-person/data.yaml --model yolov8s.pt \
        --name sar_rgb --epochs 30
    # thermal camera: YOLOv8n, HIT-UAV
    python scripts/train.py --data datasets/hit-uav-person/data.yaml --model yolov8n.pt \
        --name sar_thermal --epochs 50

On a laptop CPU one epoch takes ~1 hour (RGB) / ~12 min (thermal). Use a GPU
(Google Colab / Kaggle: notebooks/train_colab.ipynb), there it is 30-100x faster.
`--hours` limits the training time instead of the number of epochs.
The best weights are copied to models/<name>_v1.pt, which models.py uses.
"""
import argparse
import shutil
from pathlib import Path

from ultralytics import YOLO

ap = argparse.ArgumentParser()
ap.add_argument("--data", required=True)
ap.add_argument("--model", default="yolov8s.pt", help="starting weights (COCO)")
ap.add_argument("--name", required=True, help="sar_rgb or sar_thermal")
ap.add_argument("--epochs", type=int, default=30)
ap.add_argument("--hours", type=float, default=None)
ap.add_argument("--imgsz", type=int, default=640)
ap.add_argument("--batch", type=int, default=16)
ap.add_argument("--device", default=None, help="0 for GPU, cpu for CPU")
a = ap.parse_args()

model = YOLO(a.model)
model.train(data=a.data, epochs=a.epochs, time=a.hours, imgsz=a.imgsz, batch=a.batch,
            device=a.device, single_cls=True, project="runs", name=a.name, exist_ok=True,
            patience=20, close_mosaic=0, plots=True)
best = Path(model.trainer.save_dir) / "weights" / "best.pt"
Path("models").mkdir(exist_ok=True)
shutil.copy2(best, f"models/{a.name}_v1.pt")
print(f"saved models/{a.name}_v1.pt")
