# Results v1: fine-tuned models, thermal camera, test by camera view (SAR-21)

Owner: Shalmanov Assylzhan. Date: 28.11.2026. Previous results: [results-baseline.md](results-baseline.md).

Supervisor's comment after the defense: *«Тестировать ПО на других снимках, особенно снимки сбоку»*.
This document answers it: the test set is split by camera view, and every model is measured on
the same images.

## 1. What was done

| | Ordinary camera (`sar-rgb`) | Thermal camera (`sar-thermal`) |
|---|---|---|
| Start | YOLOv8s pretrained on COCO | YOLOv8n pretrained on COCO |
| Data | VisDrone2019-DET-train: 4000 tiles 640×640 cut at **native** resolution around people (37 218 people; classes *pedestrian* + *people* → *person*) | HIT-UAV train: 2029 thermal images 640×512, 8533 people (class *Person*) |
| Training | 3 epochs, CPU (2 cores), 2.4 h, batch 4, imgsz 640 | 6 epochs, CPU, 1.3 h, batch 8, imgsz 640 |
| Validation during training | 300 tiles of VisDrone-val: mAP50 0.39 → 0.46 | HIT-UAV val (290 images): mAP50 0.64 → 0.84 |
| Weights | `models/sar_rgb_v1.pt` (22 MB) | `models/sar_thermal_v1.pt` (6 MB) |

Reproduce: `scripts/prepare_datasets.py`, `scripts/train.py`; on a free GPU: `notebooks/train_colab.ipynb`.

**Ensemble for the ordinary camera.** After fine-tuning the model finds small people seen from a
drone much better, but "forgets" large close people (on `bus.jpg` it finds 1 of 4, COCO finds 4).
So `sar-rgb` runs the fine-tuned model **and** the COCO model and merges their boxes
(non-maximum suppression, IoU 0.5). Measured below: the ensemble is better than either model alone
on oblique and side views. Cost: about twice the time.

## 2. Test set by camera view (ordinary camera)

`docs/test-views.json`: 128 images of VisDrone2019-DET-val (never used for training weights),
the view of **each image labelled by hand**:

| View | Rule | Images | People |
|---|---|---|---|
| сверху (top) | camera looks straight down, no facades or horizon | 19 | 361 |
| наклон (oblique) | tilted camera, no horizon | 81 | 2125 |
| сбоку (side) | low angle, horizon or sky visible | 28 | 717 |

Command: `python -m sar_vision.evaluation ... --models coco,sar-rgb --modes balanced,accurate
--views docs/test-views.json --conf 0.15`. IoU ≥ 0.5, AP50 = 101-point.

## 3. Results: ordinary camera

| Model | Mode | View | Recall | Precision | AP50 | s / image (CPU) |
|---|---|---|---|---|---|---|
| COCO (before) | balanced | сверху | 0.042 | 0.652 | 0.045 | 0.7 |
| COCO (before) | balanced | наклон | 0.361 | 0.730 | 0.327 | 0.6 |
| COCO (before) | balanced | сбоку | 0.321 | 0.793 | 0.302 | 0.8 |
| COCO (before) | accurate | сверху | 0.066 | 0.533 | 0.063 | 3.5 |
| COCO (before) | accurate | наклон | 0.453 | 0.621 | 0.383 | 3.1 |
| COCO (before) | accurate | сбоку | 0.399 | 0.703 | 0.358 | 2.3 |
| fine-tuned only | balanced | сверху | 0.169 | 0.343 | 0.099 | 0.7 |
| fine-tuned only | balanced | наклон | 0.477 | 0.628 | 0.402 | 0.6 |
| fine-tuned only | balanced | сбоку | 0.437 | 0.547 | 0.357 | 0.6 |
| fine-tuned only | accurate | сверху | 0.247 | 0.290 | 0.097 | 3.2 |
| fine-tuned only | accurate | наклон | 0.500 | 0.480 | 0.342 | 3.2 |
| fine-tuned only | accurate | сбоку | 0.442 | 0.414 | 0.309 | 2.3 |
| **sar-rgb = fine-tuned + COCO** | **balanced** | сверху | 0.169 | 0.333 | 0.097 | 1.2 |
| **sar-rgb = fine-tuned + COCO** | **balanced** | наклон | **0.511** | 0.590 | **0.430** | 1.1 |
| **sar-rgb = fine-tuned + COCO** | **balanced** | сбоку | **0.459** | 0.534 | **0.380** | 1.2 |
| sar-rgb = fine-tuned + COCO | accurate | сверху | **0.260** | 0.287 | **0.107** | 6.3 |
| sar-rgb = fine-tuned + COCO | accurate | наклон | **0.573** | 0.449 | 0.398 | 6.2 |
| sar-rgb = fine-tuned + COCO | accurate | сбоку | **0.512** | 0.420 | 0.377 | 4.6 |

Best AP50 per view: top — sar-rgb accurate (0.107), oblique and side — sar-rgb balanced (0.430,
0.380). The highest recall in every view is sar-rgb accurate (0.26 / 0.57 / 0.51) — the mode for a
"second look" at a suspicious frame, at the price of more false boxes and ~6 s per image on a CPU.

On demo examples (`demo/`, balanced mode, threshold 0.25, people found / labelled):

| Example | View | COCO | sar-rgb |
|---|---|---|---|
| Перекрёсток сверху | top | 0 / 34 | 4 / 34 (accurate mode: 7) |
| Рынок и парковка сверху | top | 0 / 46 | 4 / 46 (accurate mode: 21) |
| Ночной перекрёсток | oblique | 9 / 107 | 55 / 107 |
| Спортплощадки, наклон | oblique | 41 / 167 | 67 / 167 |
| Спортплощадки сбоку | side | 11 / 175 | 77 / 175 |
| Проспект сбоку | side | 28 / 83 | 77 / 83 |
| bus.jpg (близко, с земли) | — | 4 / 4 | 5 / 4 (one extra box) |

## 4. Results: thermal camera

HIT-UAV **test** split (never seen in training), view from the camera angle in the file name:
top = 80–90°, oblique = 50–70°, side = 30–40°. Threshold 0.15.

| Model | Mode | View | Images / people | Recall | Precision | AP50 | s / image |
|---|---|---|---|---|---|---|---|
| COCO (before) | fast | сверху | 88 / 760 | 0.004 | 0.188 | 0.002 | 0.24 |
| COCO (before) | fast | наклон | 169 / 870 | 0.025 | 0.423 | 0.019 | 0.19 |
| COCO (before) | fast | сбоку | 98 / 981 | 0.051 | 0.610 | 0.041 | 0.20 |
| COCO (before) | balanced | сверху | | 0.045 | 0.378 | 0.020 | 0.78 |
| COCO (before) | balanced | наклон | | 0.178 | 0.540 | 0.110 | 0.81 |
| COCO (before) | balanced | сбоку | | 0.201 | 0.621 | 0.154 | 0.79 |
| **sar-thermal** | **fast (640 px)** | сверху | | **0.889** | 0.736 | **0.847** | **0.08** |
| **sar-thermal** | **fast (640 px)** | наклон | | **0.863** | 0.782 | **0.828** | **0.08** |
| **sar-thermal** | **fast (640 px)** | сбоку | | **0.872** | 0.782 | **0.841** | **0.08** |
| sar-thermal | balanced (1280 px) | сверху | | 0.664 | 0.684 | 0.593 | 0.29 |
| sar-thermal | balanced (1280 px) | наклон | | 0.729 | 0.655 | 0.656 | 0.28 |
| sar-thermal | balanced (1280 px) | сбоку | | 0.795 | 0.837 | 0.767 | 0.27 |

Thermal frames are 640×512, so upscaling to 1280 px only hurts; the system always runs the thermal
model at 640 px (`fixed_mode` in `models.py`).

## 5. Conclusions

1. **Thermal camera works best of all**: recall 0.86–0.89 from any angle, 0.08 s per frame on a CPU.
   A person is a warm spot on a cold background; the COCO model, trained on colour photos, sees
   almost nothing there (recall ≤ 0.05). Thermal frames also work at night.
2. **Ordinary camera, oblique and side views** (the supervisor's request): the ensemble raised AP50
   from 0.33 to 0.43 (oblique) and from 0.30 to 0.38 (side); recall from 0.36 to 0.51 and from
   0.32 to 0.46 in the same mode (accurate mode: up to 0.57 and 0.51). At night (demo) 9 → 55 people.
3. **Ordinary camera, straight from the top is still the weak spot**: recall 0.04 → 0.17–0.26, AP50
   0.05 → 0.11. People there are 5–10 px; 3 epochs on a CPU are not enough.
4. **Precision went down** (0.65–0.79 → 0.53–0.59): more false alarms. In SAR this is the right
   trade (a missed person is worse than a false box the operator rejects in one click), but it has
   to be improved by longer training.

## 6. Honest limitations

- Short CPU training (3 and 6 epochs). The same scripts on a GPU (Colab notebook) can run 30–50 epochs.
- VisDrone is a city dataset; SAR terrain (forest, mountains, lying people) is not covered yet.
  Next datasets: SARD (people lying, sitting, in grass and forest), HERIDAL.
- The views were labelled by one person (by eye); 19 top-view images is a small group.
- The best training checkpoint was chosen on VisDrone-val tiles, the test images are also from
  VisDrone-val (a different subset of images was not reserved). Weights were never trained on them.

## 7. Next steps to the MVP (January 2027)

1. GPU training 30+ epochs (`notebooks/train_colab.ipynb`), more top-view tiles; compare with this table.
2. Add SARD / HERIDAL for nature scenes and lying people.
3. Choose the confidence threshold from the precision-recall curve for each model.
