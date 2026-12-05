# Обученные модели

| Файл | Модель | Камера | Обучение |
|---|---|---|---|
| `sar_rgb_v1.pt` | YOLOv8s, 1 класс *person* | обычная | дообучена с COCO на 4000 фрагментах 640×640 из VisDrone2019-DET-train (люди в исходном размере) |
| `sar_thermal_v1.pt` | YOLOv8n, 1 класс *person* | тепловизор | обучена с COCO на HIT-UAV train (2029 тепловых снимков) |

Базовая модель `yolov8s.pt` (COCO) скачивается автоматически, в git её нет.

Как получены: `scripts/prepare_datasets.py` + `scripts/train.py` (параметры в `docs/results-v1.md`).
Повторить на GPU: `notebooks/train_colab.ipynb`. Новые версии — `*_v2.pt` и запись в
`src/sar_vision/detection/models.py`.

v1 обучены на CPU с ограничением по времени (несколько эпох), это первая версия.
Полное обучение на GPU (30–50 эпох) должно дать ещё лучше — план в `docs/results-v1.md`.

**v2 (05.12.2026), not adopted:** fine-tuned from v1 on top-view tiles (2 epochs, CPU) — worse than
v1 in the normal mode and on oblique/side views; see docs/results-v2.md, section 3. Not in the repository.
