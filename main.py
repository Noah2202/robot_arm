import glob
import os
import re
from board_detection import (
    detect_board_corners,
    draw_board_overlay,
    get_perspective_matrix,
)
import cv2 as cv
import numpy as np
from piece_detection import PieceDetector


def load_piece_icons(folder="assets/pieces", sq=80):
  icons = {}
  codes = [
      "wP",
      "wR",
      "wN",
      "wB",
      "wQ",
      "wK",
      "bP",
      "bR",
      "bN",
      "bB",
      "bQ",
      "bK",
  ]
  pad = int(sq * 0.1)
  icon_size = sq - 2 * pad

  for code in codes:
    path = os.path.join(folder, f"{code}.png")
    img = cv.imread(path, cv.IMREAD_UNCHANGED)
    if img is not None:
      icons[code] = cv.resize(
          img, (icon_size, icon_size), interpolation=cv.INTER_AREA
      )
  return icons


def draw_2d_board(detections, icons, board_px=640):
  sq = board_px // 8
  pad = int(sq * 0.1)
  img = np.zeros((board_px, board_px, 3), dtype=np.uint8)
  cols, rows = "abcdefgh", "87654321"

  for r in range(8):
    for c in range(8):
      x1, y1 = c * sq, r * sq
      color = (210, 232, 248) if (r + c) % 2 == 0 else (125, 165, 200)
      cv.rectangle(img, (x1, y1), (x1 + sq, y1 + sq), color, -1)
      cv.putText(
          img,
          f"{cols[c]}{rows[r]}",
          (x1 + 4, y1 + 14),
          cv.FONT_HERSHEY_SIMPLEX,
          0.35,
          (40, 40, 40),
          1,
      )

  for r_idx, c_idx, label in detections:
    code = PieceDetector.to_piece_code(label)
    icon = icons.get(code)
    if icon is None:
      continue
    x1, y1 = c_idx * sq + pad, r_idx * sq + pad
    h, w = icon.shape[:2]
    if icon.shape[2] == 4:
      alpha = icon[:, :, 3:4] / 255.0
      img[y1 : y1 + h, x1 : x1 + w] = (
          alpha * icon[:, :, :3] + (1 - alpha) * img[y1 : y1 + h, x1 : x1 + w]
      ).astype(np.uint8)
    else:
      img[y1 : y1 + h, x1 : x1 + w] = icon

  return img


detector = PieceDetector()
print("Klassen:", detector.model.names)

capture = cv.VideoCapture(4)
manual_points = []
auto_mode = False


def on_mouse(event, x, y, flags, param):
  global auto_mode
  if event == cv.EVENT_LBUTTONDOWN:
    auto_mode = False
    if len(manual_points) == 4:
      manual_points.clear()
    manual_points.append((x, y))


board_px = 640
piece_icons = load_piece_icons("assets/pieces", sq=board_px // 8)

cv.namedWindow("Video")
cv.setMouseCallback("Video", on_mouse)

os.makedirs("weights/training_bilder", exist_ok=True)
files = glob.glob("weights/training_bilder/cam_*.jpg")

max_idx = -1
for f in files:
  m = re.search(r"cam_(\d+)\.jpg$", os.path.basename(f))
  if m:
    max_idx = max(max_idx, int(m.group(1)))

save_idx = max_idx + 1
size = 800

locked_corners = None
candidate_corners = None
stable_count = 0

while True:
  isTrue, frame = capture.read()
  if not isTrue:
    break

  raw_frame = frame.copy()
  active_corners = None

  if auto_mode:
    found = detect_board_corners(raw_frame)
    if found is not None:
      if (
          candidate_corners is not None
          and np.mean(np.abs(found - candidate_corners)) < 18
      ):
        candidate_corners = found
        stable_count += 1
      else:
        candidate_corners = found
        stable_count = 1

      if stable_count >= 5:
        locked_corners = candidate_corners
    active_corners = locked_corners
  elif len(manual_points) == 4:
    active_corners = np.array(manual_points, dtype=np.float32)

  for pt in manual_points:
    cv.circle(frame, pt, 5, (0, 0, 255), -1)

  if active_corners is not None:
    frame = draw_board_overlay(frame, active_corners, size=size)
    matrix = get_perspective_matrix(active_corners, size=size)

    detections, board_state, annotated = detector.detect_and_map(
        raw_frame, matrix, size=size, draw_frame=frame, draw_annotated=True
    )
    if annotated is not None:
      cv.imshow("Board", annotated)

    changes = detector.update_move(board_state)
    if changes:
      print("Aenderung:", changes)

    board_2d = draw_2d_board(detections, piece_icons, board_px=board_px)
    cv.imshow("2d Board", board_2d)

  status_text = (
      "AUTO: FOUND"
      if (auto_mode and active_corners is not None)
      else ("AUTO: SEARCHING" if auto_mode else "MANUAL")
  )
  cv.putText(
      frame, status_text, (15, 30), cv.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2
  )

  cv.imshow("Video", frame)

  key = cv.waitKey(20) & 0xFF
  if key == ord("d"):
    break
  elif key == ord("r"):
    manual_points.clear()
    locked_corners = None
    candidate_corners = None
    stable_count = 0
    auto_mode = True
  elif key == ord("s"):
    cv.imwrite(f"weights/training_bilder/cam_{save_idx:04d}.jpg", raw_frame)
    save_idx += 1

capture.release()
cv.destroyAllWindows()
