import random
import shutil
import sys
from pathlib import Path

from ultralytics import YOLO

BASE = Path(__file__).resolve().parent
BASE_MODEL = BASE / "chess-model-yolov8m.pt"
IMAGE_DIR = BASE / "training_bilder"
LABEL_DIR = BASE / "labels"
DATASET_DIR = BASE / "dataset"
RUNS_DIR = BASE / "runs"
OUTPUT_MODEL = BASE / "chess-model-finetuned.pt"

IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".bmp"}
VAL_FRACTION = 0.2
SEED = 42


def list_images():
  return sorted(
      p for p in IMAGE_DIR.iterdir() if p.suffix.lower() in IMAGE_SUFFIXES
  )


def class_names():
  names = YOLO(str(BASE_MODEL)).names
  return [names[i] for i in sorted(names)]


def auto_label(conf=0.35, overwrite=False):
  LABEL_DIR.mkdir(exist_ok=True)
  model = YOLO(str(BASE_MODEL))
  names = model.names
  (LABEL_DIR / "classes.txt").write_text(
      "\n".join(names[i] for i in sorted(names)) + "\n"
  )

  todo = [
      p for p in list_images()
      if overwrite or not (LABEL_DIR / f"{p.stem}.txt").exists()
  ]
  if not todo:
    print("Alle Bilder haben bereits Labels.")
    return

  for img in todo:
    result = model.predict(source=str(img), conf=conf, imgsz=640, verbose=False)[0]
    stem = img.stem
    lines = [
        f"{int(c)} {x:.6f} {y:.6f} {w:.6f} {h:.6f}"
        for c, (x, y, w, h) in zip(
            result.boxes.cls.tolist(), result.boxes.xywhn.tolist()
        )
    ]
    (LABEL_DIR / f"{stem}.txt").write_text(
        "\n".join(lines) + ("\n" if lines else "")
    )
    print(f"{stem}: {len(lines)} Figuren")

  print(f"Labels gespeichert in {LABEL_DIR}")


def build_dataset():
  images = [p for p in list_images() if (LABEL_DIR / f"{p.stem}.txt").exists()]
  if len(images) < 2:
    sys.exit("Zu wenige gelabelte Bilder. Zuerst: python train_model.py label")

  random.Random(SEED).shuffle(images)
  n_val = max(1, round(len(images) * VAL_FRACTION))
  splits = {"val": images[:n_val], "train": images[n_val:]}

  if DATASET_DIR.exists():
    shutil.rmtree(DATASET_DIR)
  for split, files in splits.items():
    img_out = DATASET_DIR / "images" / split
    lbl_out = DATASET_DIR / "labels" / split
    img_out.mkdir(parents=True)
    lbl_out.mkdir(parents=True)
    for img in files:
      shutil.copy2(img, img_out / img.name)
      shutil.copy2(LABEL_DIR / f"{img.stem}.txt", lbl_out / f"{img.stem}.txt")

  names = class_names()
  yaml_lines = [
      f"path: {DATASET_DIR}",
      "train: images/train",
      "val: images/val",
      f"nc: {len(names)}",
      "names:",
  ] + [f"  {i}: {name}" for i, name in enumerate(names)]
  data_yaml = DATASET_DIR / "data.yaml"
  data_yaml.write_text("\n".join(yaml_lines) + "\n")

  print(f"Datensatz: {len(splits['train'])} Training, {len(splits['val'])} Validierung")
  return data_yaml


def train(epochs=25, imgsz=416, batch=2):
  data_yaml = build_dataset()
  model = YOLO(str(BASE_MODEL))
  model.train(
      data=str(data_yaml),
      epochs=epochs,
      imgsz=imgsz,
      batch=batch,
      patience=15,
      workers=0,
      project=str(RUNS_DIR),
      name="chess",
      exist_ok=True,
      seed=SEED,
  )

  best = RUNS_DIR / "chess" / "weights" / "best.pt"
  if best.exists():
    shutil.copy2(best, OUTPUT_MODEL)
    print(f"Fertiges Modell: {OUTPUT_MODEL}")


if __name__ == "__main__":
  command = sys.argv[1] if len(sys.argv) > 1 else "all"
  if command == "label":
    auto_label(overwrite="--overwrite" in sys.argv)
  elif command == "train":
    train()
  elif command == "all":
    auto_label()
    train()
  else:
    sys.exit("Verwendung: python train_model.py [label [--overwrite] | train | all]")
