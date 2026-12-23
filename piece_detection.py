import cv2 as cv
import numpy as np
from ultralytics import YOLO

COLUMNS = "abcdefgh"
ROWS = "87654321"

PIECE_MAP = {
    "white-pawn": "wP",
    "white-rook": "wR",
    "white-knight": "wN",
    "white-bishop": "wB",
    "white-queen": "wQ",
    "white-king": "wK",
    "black-pawn": "bP",
    "black-rook": "bR",
    "black-knight": "bN",
    "black-bishop": "bB",
    "black-queen": "bQ",
    "black-king": "bK",
}


class PieceDetector:

  def __init__(
      self,
      model_path="https://github.com/siromermer/Dynamic-Chess-Board-Piece-Extraction/raw/main/chess-model-yolov8m.pt",
      imgsz=640,
      conf=0.4,
      foot_factor=0.8,
      stable_frames=4,
  ):
    self.model = YOLO(model_path)
    self.imgsz = imgsz
    self.conf = conf
    self.foot_factor = foot_factor
    self.stable_frames = stable_frames
    self.committed_state = self._empty_state()
    self._pending_state = None
    self._pending_count = 0

  @staticmethod
  def _empty_state():
    return {f"{c}{r}": None for r in ROWS for c in COLUMNS}

  @staticmethod
  def to_piece_code(label):
    key = label.lower().replace("_", "-")
    return PIECE_MAP.get(key)

  def detect_and_map(
      self, frame, matrix, size=800, draw_frame=None, draw_annotated=False
  ):
    results = self.model(
        frame, imgsz=self.imgsz, conf=self.conf, verbose=False
    )[0]
    annotated = results.plot() if draw_annotated else None
    cell = size // 8
    detections = []
    board_state = self._empty_state()

    if matrix is None:
      return detections, board_state, annotated

    for box in results.boxes:
      x1, y1, x2, y2 = box.xyxy[0].tolist()
      fx = (x1 + x2) / 2.0
      fy = y1 + self.foot_factor * (y2 - y1)

      if draw_frame is not None:
        cv.circle(draw_frame, (int(fx), int(fy)), 4, (0, 255, 255), -1)

      foot_pt = np.array([[[fx, fy]]], dtype=np.float32)
      wx, wy = cv.perspectiveTransform(foot_pt, matrix)[0][0]

      if 0 <= wx < size and 0 <= wy < size:
        col_idx = min(max(int(wx // cell), 0), 7)
        row_idx = min(max(int(wy // cell), 0), 7)
        cls_id = int(box.cls[0])
        label = self.model.names[cls_id]
        code = self.to_piece_code(label)
        detections.append((row_idx, col_idx, label))
        if code is not None:
          sq_name = f"{COLUMNS[col_idx]}{ROWS[row_idx]}"
          board_state[sq_name] = code

    return detections, board_state, annotated

  def update_move(self, current_state):
    if current_state == self._pending_state:
      self._pending_count += 1
    else:
      self._pending_state = current_state
      self._pending_count = 1

    if (
        self._pending_count >= self.stable_frames
        and current_state != self.committed_state
    ):
      changed = [
          (sq, self.committed_state[sq], current_state[sq])
          for sq in self.committed_state
          if self.committed_state[sq] != current_state[sq]
      ]
      self.committed_state = dict(current_state)
      return changed

    return None