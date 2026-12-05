# Results v2: frames shot from the top, false alarms, map (05.12.2026)

Owner of the detection part: Shalmanov Assylzhan; geolocation check: Kurmantayev Ali.
Previous: [results-v1.md](results-v1.md).

After the defense the weak spot was clear: frames shot straight down (people of 5–10 px) and
many false boxes there. This round: a bigger honest test set, an attempt to train for top views,
thresholds against false alarms, and the map.

## 1. A bigger test set of top views

The old top group had only 19 images (361 people) — too small for conclusions.
New: **42 images, 1099 people** from VisDrone2019-DET **test-dev** (never used for training or
for choosing checkpoints), camera (almost) straight down, each image checked by eye:
`docs/test-views-top-testdev.json`.

```
python -m sar_vision.evaluation --images VisDrone2019-DET-test-dev/images \
  --labels VisDrone2019-DET-test-dev/annotations --format visdrone \
  --models coco,sar-rgb --modes balanced --views docs/test-views-top-testdev.json --conf 0.15
```

| Model | Mode | Recall | Precision | AP50 | s / image (CPU) |
|---|---|---|---|---|---|
| COCO (before fine-tuning) | balanced | 0.107 | 0.707 | 0.093 | 0.7 |
| COCO | accurate | 0.139 | 0.648 | 0.113 | 3.5 |
| **sar-rgb v1 (fine-tuned + COCO)** | **balanced** | **0.298** | 0.551 | **0.233** | 1.3 |
| fine-tuned v1 alone | balanced | 0.288 | 0.577 | 0.229 | 0.6 |
| sar-rgb v1 | zoom ×2 (320 px tiles) | 0.327 | 0.346 | 0.141 | 9.2 |

On the bigger set the fine-tuned model already finds **2.8× more people from the top** than the
model we defended with (recall 0.11 → 0.30, AP50 0.09 → 0.23). Tiling / zooming top frames adds a
few people but many false boxes — that is why the "accurate" mode looked so noisy on top frames.

## 2. False alarms: which threshold for top views

Same 42 images, sar-rgb balanced; per image on average (there are 26 people per image):

| Threshold | Recall | Precision | True boxes | **False boxes** |
|---|---|---|---|---|
| 15 % | 0.30 | 0.55 | 7.8 | 6.3 |
| 25 % (default) | 0.20 | 0.69 | 5.3 | 2.4 |
| **35 %** | 0.15 | 0.79 | 3.8 | **1.0** |
| 45 % | 0.10 | 0.88 | 2.6 | 0.4 |
| COCO model, 25 % | 0.07 | 0.78 | 1.8 | 0.5 |

At the same share of false boxes as the old model (precision ≈ 0.78), the fine-tuned model finds
**2× more people** (3.8 vs 1.8 per frame). Recommendation for top views: threshold **35 %**
(hint under the slider).

## 3. Attempt: model v2 trained for top views — not adopted

Data (`scripts/prepare_datasets.py visdrone-top`): 33 top-view sequences of VisDrone-train
(`docs/train-top-sequences.txt`) → 2000 tiles of 320 px enlarged ×2 (9258 people), 600 native
tiles, 400 empty tiles (shadows, roofs, litter — "not a person"), plus 1200 general tiles.
Fine-tuned from v1, 2 epochs, CPU, 2.3 h.

| | top (42 img), balanced | top, zoom ×2 | oblique (val) | side (val) |
|---|---|---|---|---|
| v1 alone | **0.229** | 0.121 | **0.402** | **0.357** |
| v2 | 0.190 | 0.197 | 0.344 | 0.339 |

(AP50.) v2 made the zoom mode much cleaner (precision 0.35 → 0.59) but is worse in the normal
mode and on other views: 2 epochs are not enough to learn the new data, and the model partly
forgot the old. **v1 stays the working model**; the zoom mode was removed from the interface.
The data recipe is in the Colab notebook — with a GPU (30+ epochs) it is worth trying again.

## 4. Map

- **Tilted camera**: coordinates are now computed by intersecting the ray through the pixel with
  the ground, using the gimbal pitch (from DJI XMP `GimbalPitchDegree` or the form). For a camera
  looking straight down the result equals the old formula (test).
- The person's point is the bottom of the box (feet on the ground).
- The map shows the drone, the ground area of the frame and the distance/direction of each person.
- **Check on real DJI photos** (OpenDroneMap *toledo*, DJI Phantom 3, 122 m):
  [geolocation-check.md](geolocation-check.md) — the same ground point computed from two photos
  differs by **4.9 m** (median; 90 % ≤ 12.7 m); scale agrees with GPS within ~9 %.

## 5. Next steps (MVP, January)

1. GPU training (Colab notebook): v1 data + top-view tiles, 30+ epochs; compare with tables 1–3.
2. Lying people in nature: SARD dataset.
3. Absolute accuracy of the map: photos with ground control points of known coordinates.
