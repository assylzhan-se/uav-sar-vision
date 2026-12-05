"""Prepare training data (owner: Shalmanov Assylzhan). Both datasets get ONE class: person.

    # VisDrone-DET (download: github.com/ultralytics/assets/releases, VisDrone2019-DET-*.zip)
    python scripts/prepare_datasets.py visdrone --train VisDrone2019-DET-train \
        --val VisDrone2019-DET-val --out datasets/visdrone-person --tiles 4000

    # HIT-UAV thermal (git clone https://github.com/suojiashun/HIT-UAV-Infrared-Thermal-Dataset)
    python scripts/prepare_datasets.py hit-uav --src HIT-UAV-Infrared-Thermal-Dataset \
        --out datasets/hit-uav-person

VisDrone images are cut into 640x640 tiles at NATIVE resolution: small people keep their real
pixel size (what a drone sees), so the model learns them instead of COCO-size people.
VisDrone categories 1 (pedestrian) and 2 (people) become 'person'.
"""
import argparse
import random
import shutil
from pathlib import Path

import cv2

def boxes(ann):
    out = []
    for line in ann.read_text().splitlines():
        p = line.strip().rstrip(",").split(",")
        if len(p) < 6 or p[5] not in ("1", "2"):
            continue
        x, y, w, h = map(float, p[:4])
        if w >= 2 and h >= 2:
            out.append((x, y, x + w, y + h))
    return out

def tiles(img_dir, ann_dir, out, split, n_tiles, seed, T=640, neg_ratio=0.1, zoom=1.0,
          sequences=None, negatives=0, prefix=""):
    rnd = random.Random(seed)
    (out / "images" / split).mkdir(parents=True, exist_ok=True)
    (out / "labels" / split).mkdir(parents=True, exist_ok=True)
    imgs = sorted(img_dir.glob("*.jpg"))
    if sequences is not None:                       # only these VisDrone sequences (e.g. top views)
        imgs = [p for p in imgs if p.name.split("_")[0] in sequences]
    rnd.shuffle(imgs)
    C = int(round(T / zoom))                        # crop size; zoom 2 -> 320 px crop shown at 640 px
    made = persons = 0
    per_img = max(1, n_tiles // len(imgs) + 1)
    for ip in imgs:
        if made >= n_tiles: break
        bx = boxes(ann_dir / (ip.stem + ".txt"))
        img = cv2.imread(str(ip)); H, W = img.shape[:2]
        for _ in range(per_img if bx else 1):
            if made >= n_tiles: break
            if bx and rnd.random() > neg_ratio:       # centre the tile on a random person
                b = rnd.choice(bx); cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
                x0 = int(min(max(cx - rnd.uniform(0.2, 0.8) * C, 0), max(W - C, 0)))
                y0 = int(min(max(cy - rnd.uniform(0.2, 0.8) * C, 0), max(H - C, 0)))
            else:
                x0, y0 = rnd.randint(0, max(W - C, 0)), rnd.randint(0, max(H - C, 0))
            crop = img[y0:y0 + C, x0:x0 + C]; ch, cw = crop.shape[:2]
            lines = []
            for (a, b_, c, d) in bx:
                ia = max(0, min(c, x0 + cw) - max(a, x0)) * max(0, min(d, y0 + ch) - max(b_, y0))
                if ia < 0.5 * (c - a) * (d - b_): continue
                X1, Y1 = max(a, x0) - x0, max(b_, y0) - y0
                X2, Y2 = min(c, x0 + cw) - x0, min(d, y0 + ch) - y0
                lines.append(f"0 {(X1+X2)/2/cw:.6f} {(Y1+Y2)/2/ch:.6f} {(X2-X1)/cw:.6f} {(Y2-Y1)/ch:.6f}")
            name = f"{prefix}{ip.stem}_{x0}_{y0}"
            if zoom != 1.0:
                crop = cv2.resize(crop, (int(cw * zoom), int(ch * zoom)), interpolation=cv2.INTER_CUBIC)
            cv2.imwrite(str(out / "images" / split / f"{name}.jpg"), crop, [cv2.IMWRITE_JPEG_QUALITY, 92])
            (out / "labels" / split / f"{name}.txt").write_text("\n".join(lines) + ("\n" if lines else ""))
            made += 1; persons += len(lines)
    # hard negatives: crops with NO people (shadows, litter, roofs) teach the model what is not a person
    neg = 0
    for ip in imgs * 3:
        if neg >= negatives: break
        bx = boxes(ann_dir / (ip.stem + ".txt"))
        img = cv2.imread(str(ip)); H, W = img.shape[:2]
        x0, y0 = rnd.randint(0, max(W - C, 0)), rnd.randint(0, max(H - C, 0))
        if any(a < x0 + C and c > x0 and b_ < y0 + C and d > y0 for a, b_, c, d in bx):
            continue
        crop = img[y0:y0 + C, x0:x0 + C]
        if zoom != 1.0:
            crop = cv2.resize(crop, (crop.shape[1] * int(zoom), crop.shape[0] * int(zoom)))
        name = f"{prefix}neg_{ip.stem}_{x0}_{y0}"
        cv2.imwrite(str(out / "images" / split / f"{name}.jpg"), crop, [cv2.IMWRITE_JPEG_QUALITY, 92])
        (out / "labels" / split / f"{name}.txt").write_text("")
        neg += 1
    print(f"{split}{' ' + prefix if prefix else ''}: {made} tiles, {persons} people, {neg} empty tiles")


def hit_uav(src: Path, out: Path) -> None:
    """HIT-UAV (github.com/suojiashun/HIT-UAV-Infrared-Thermal-Dataset, CC BY 4.0) -> class 'person'.
    HIT-UAV classes: 0 Person, 1 Car, 2 Bicycle, 3 OtherVehicle, 4 DontCare."""
    for split in ("train", "val", "test"):
        (out / "images" / split).mkdir(parents=True, exist_ok=True)
        (out / "labels" / split).mkdir(parents=True, exist_ok=True)
        n_img = n_obj = 0
        for lab in sorted((src / "yolo_labels" / split).glob("*.txt")):
            img = src / "normal_xml" / "JPEGImages" / (lab.stem + ".jpg")
            if not img.exists():
                continue
            lines = [l for l in lab.read_text().splitlines() if l.strip().startswith("0 ")]
            (out / "labels" / split / lab.name).write_text("\n".join(lines) + ("\n" if lines else ""))
            shutil.copy2(img, out / "images" / split / img.name)
            n_img += 1
            n_obj += len(lines)
        print(f"hit-uav {split}: {n_img} images, {n_obj} people")
    (out / "data.yaml").write_text(f"path: {out.resolve()}\ntrain: images/train\nval: images/val\n"
                                   "test: images/test\nnames:\n  0: person\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("visdrone", help="VisDrone-DET train/val -> 640 px person tiles")
    v.add_argument("--train", type=Path, required=True, help="VisDrone2019-DET-train folder")
    v.add_argument("--val", type=Path, required=True, help="VisDrone2019-DET-val folder")
    v.add_argument("--out", type=Path, default=Path("datasets/visdrone-person"))
    v.add_argument("--tiles", type=int, default=4000, help="number of training tiles")
    t = sub.add_parser("visdrone-top", help="(v2) extra tiles from top views, zoomed x2 + empty tiles")
    t.add_argument("--train", type=Path, required=True)
    t.add_argument("--sequences", type=Path, required=True, help="text file: top-view sequence ids")
    t.add_argument("--out", type=Path, default=Path("datasets/visdrone-person-v2"))
    t.add_argument("--tiles", type=int, default=2000, help="zoomed people tiles")
    t.add_argument("--native", type=int, default=600, help="native (zoom 1) top-view tiles")
    t.add_argument("--negatives", type=int, default=400, help="zoomed tiles without people")
    t.add_argument("--zoom", type=float, default=2.0)
    h = sub.add_parser("hit-uav", help="HIT-UAV thermal -> person dataset")
    h.add_argument("--src", type=Path, required=True, help="cloned HIT-UAV repository")
    h.add_argument("--out", type=Path, default=Path("datasets/hit-uav-person"))
    a = ap.parse_args()
    if a.cmd == "visdrone":
        tiles(a.train / "images", a.train / "annotations", a.out, "train", a.tiles, 0)
        tiles(a.val / "images", a.val / "annotations", a.out, "val", 300, 1)
        (a.out / "data.yaml").write_text(f"path: {a.out.resolve()}\ntrain: images/train\n"
                                         "val: images/val\nnames:\n  0: person\n")
    elif a.cmd == "visdrone-top":
        seqs = set(a.sequences.read_text().split())
        tiles(a.train / "images", a.train / "annotations", a.out, "train", a.tiles, 2, zoom=a.zoom,
              sequences=seqs, negatives=a.negatives, prefix="topz_")
        tiles(a.train / "images", a.train / "annotations", a.out, "train", a.native, 3,
              sequences=seqs, prefix="top1_")
    else:
        hit_uav(a.src, a.out)


if __name__ == "__main__":
    main()
