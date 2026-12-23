import cv2 as cv
import numpy as np



_CRIT = (cv.TERM_CRITERIA_EPS + cv.TERM_CRITERIA_MAX_ITER, 20, 0.05)

_Q = np.array(
    [[0.2, 0.2], [0.35, 0.2], [0.2, 0.35], [0.35, 0.35], [0.28, 0.28]],
    dtype=np.float32,
)
_UNIT_CELL = np.array([[0, 0], [1, 0], [0, 1], [1, 1]], np.float32)
_PAIRS = np.array(np.triu_indices(6, 1)).T



def order_points(pts):
  pts = np.asarray(pts, dtype=np.float32).reshape(4, 2)
  center = pts.mean(axis=0)
  ang = np.arctan2(pts[:, 1] - center[1], pts[:, 0] - center[0])
  pts = pts[np.argsort(ang)]  # Bild-y zeigt nach unten -> Uhrzeigersinn
  start = np.argmin(pts.sum(axis=1))
  return np.roll(pts, -start, axis=0)


def _preprocess(frame):
  gray = frame if frame.ndim == 2 else cv.cvtColor(frame, cv.COLOR_BGR2GRAY)
  clahe = cv.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
  return clahe.apply(gray)


def _project(H, pts):
  pts = np.asarray(pts, dtype=np.float32).reshape(-1, 1, 2)
  return cv.perspectiveTransform(pts, H).reshape(-1, 2)


def _sample(img, pts):
  """Bilineares Abtasten von img (float32) an (x, y)-Punkten."""
  pts = np.asarray(pts, dtype=np.float32).reshape(-1, 2)
  n = len(pts)
  cols = 512
  rows = -(-n // cols)
  m = np.zeros((rows * cols, 2), np.float32)
  m[:n] = pts
  m = m.reshape(rows, cols, 2)
  out = cv.remap(
      img, m[..., 0], m[..., 1], cv.INTER_LINEAR,
      borderMode=cv.BORDER_REPLICATE,
  )
  return out.reshape(-1)[:n]


def _parity(nodes):
  nodes = np.asarray(nodes).reshape(-1, 2)
  return np.where((nodes[:, 0] + nodes[:, 1]) % 2 == 0, 1.0, -1.0)


def _fit_h(known):
  if len(known) < 4:
    return None
  src = np.array(list(known.keys()), np.float32)
  if len(np.unique(src[:, 0])) < 2 or len(np.unique(src[:, 1])) < 2:
    return None
  dst = np.array(list(known.values()), np.float32)
  H, _ = cv.findHomography(src, dst, 0)
  return H


def _saddle_score(quads):
  a, b, c, d = quads  # oben-links, oben-rechts, unten-links, unten-rechts
  diffs = np.stack([a - b, a - c, d - b, d - c], axis=1)
  same = np.all(diffs > 0, axis=1) | np.all(diffs < 0, axis=1)
  score = np.sign(diffs[:, 0]) * np.abs(diffs).min(axis=1)
  return np.where(same, score, 0.0)


def _saddle(img, H, nodes):
  nodes = np.asarray(nodes, dtype=np.float32).reshape(-1, 2)
  n = len(nodes)
  quads = []
  for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
    off = _Q * np.array([sx, sy], np.float32)
    lp = (nodes[:, None, :] + off[None, :, :]).reshape(-1, 2)
    quads.append(_sample(img, _project(H, lp)).reshape(n, -1).mean(axis=1))
  return _saddle_score(quads)


def _saddle_local(img, centers, ju, jv):
  n = len(centers)
  quads = []
  for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
    off = _Q * np.array([sx, sy], np.float32)
    ip = (
        centers[:, None, :]
        + off[None, :, 0:1] * ju[:, None, :]
        + off[None, :, 1:2] * jv[:, None, :]
    )
    quads.append(_sample(img, ip.reshape(-1, 2)).reshape(n, -1).mean(axis=1))
  return _saddle_score(quads)


def _cell_size(H, node):
  p = _project(H, [node, (node[0] + 1, node[1]), (node[0], node[1] + 1)])
  return float(min(np.linalg.norm(p[1] - p[0]), np.linalg.norm(p[2] - p[0])))

def _chess_response(img, radius):
  pad = radius + 1
  p = cv.copyMakeBorder(img, pad, pad, pad, pad, cv.BORDER_REFLECT)
  h, w = img.shape
  ring = []
  for n in range(16):
    a = 2 * np.pi * n / 16
    dx = int(round(radius * np.cos(a)))
    dy = int(round(radius * np.sin(a)))
    ring.append(p[pad + dy : pad + dy + h, pad + dx : pad + dx + w])
  sr = np.zeros_like(img)
  for n in range(4):
    s1 = cv.add(ring[n], ring[n + 8])
    s2 = cv.add(ring[n + 4], ring[n + 12])
    sr = cv.add(sr, cv.absdiff(s1, s2))
  dr = np.zeros_like(img)
  for n in range(8):
    dr = cv.add(dr, cv.absdiff(ring[n], ring[n + 8]))
  mean_ring = ring[0].copy()
  for n in range(1, 16):
    mean_ring = cv.add(mean_ring, ring[n])
  mr = cv.absdiff(mean_ring * (1.0 / 16.0), cv.blur(img, (3, 3)))
  return sr - dr - 16.0 * mr


def _corner_candidates(gray, blur, max_n=200):
  resp = _chess_response(blur, 5)
  peak = resp == cv.dilate(resp, np.ones((7, 7), np.uint8))
  thr = max(0.04 * float(resp.max()), 30.0)
  ys, xs = np.nonzero(peak & (resp > thr))
  if len(xs) < 4:
    return np.zeros((0, 2), np.float32)
  order = np.argsort(-resp[ys, xs])[:max_n]
  pts = np.stack([xs[order], ys[order]], axis=1).astype(np.float32)
  pts = pts.reshape(-1, 1, 2)
  cv.cornerSubPix(gray, pts, (3, 3), (-1, -1), _CRIT)
  return pts.reshape(-1, 2)


def _seed_cells(pts, max_seeds=150):

  n = len(pts)
  if n < 7:
    return
  d = np.linalg.norm(pts[:, None] - pts[None], axis=2)
  np.fill_diagonal(d, np.inf)
  nn = np.argsort(d, axis=1)[:, :6]
  for p in range(min(n, max_seeds)):
    a, b = nn[p][_PAIRS[:, 0]], nn[p][_PAIRS[:, 1]]
    va, vb = pts[a] - pts[p], pts[b] - pts[p]
    la, lb = np.linalg.norm(va, axis=1), np.linalg.norm(vb, axis=1)
    cos = np.abs((va * vb).sum(axis=1)) / (la * lb + 1e-6)
    ok = (
        (np.minimum(la, lb) >= 6)
        & (np.maximum(la, lb) <= 2.5 * np.minimum(la, lb))
        & (cos <= 0.7)
    )
    if not np.any(ok):
      continue
    a, b, la, lb = a[ok], b[ok], la[ok], lb[ok]
    pred = pts[a] + pts[b] - pts[p]
    cand = nn[a]  # die vierte Ecke ist ein Nachbar von a
    dist = np.linalg.norm(pts[cand] - pred[:, None], axis=2)
    best = np.argmin(dist, axis=1)
    rows = np.arange(len(a))
    c = cand[rows, best]
    good = dist[rows, best] < 0.25 * np.minimum(la, lb)
    good &= (c != p) & (c != b)
    for k in np.argsort(la + lb):
      if good[k]:
        yield np.stack([pts[p], pts[a[k]], pts[b[k]], pts[c[k]]])


def _check_seed(blur, quad):
  H = cv.getPerspectiveTransform(_UNIT_CELL, quad.astype(np.float32))

  pts = np.array(
      [[x + 0.5, y + 0.5] for y in (-1, 0, 1) for x in (-1, 0, 1)]
      + [[0.2, 0.2], [0.8, 0.2], [0.2, 0.8], [0.8, 0.8]],
      np.float32,
  )
  v = _sample(blur, _project(H, pts))
  inner = v[9:]
  v = v[:9].reshape(3, 3)
  edge = np.array([v[0, 1], v[1, 0], v[1, 2], v[2, 1]]) - v[1, 1]
  diag = np.array([v[0, 0], v[0, 2], v[2, 0], v[2, 2]]) - v[1, 1]

  e_mean = np.abs(edge).mean()
  if e_mean < 8.0 or inner.max() - inner.min() > 0.5 * e_mean:
    return None
  if np.count_nonzero(np.abs(diag) < 0.5 * e_mean) < 2:
    return None
  s = _saddle(blur, H, _UNIT_CELL) * _parity(_UNIT_CELL)
  if not (np.all(s > 0) or np.all(s < 0)):
    return None
  polarity = 1.0 if s[0] > 0 else -1.0
  contrast = float(np.median(np.abs(s)))
  if contrast < 8.0:
    return None

  if np.count_nonzero(polarity * edge < -0.3 * contrast) < 3:
    return None
  return polarity, contrast


def _predict_batch(keys, vals, cand):

  k = len(cand)
  pred = np.full((k, 2), np.nan)
  ju = np.zeros((k, 2))
  jv = np.zeros((k, 2))
  sets = []
  for n in cand:
    dist = np.abs(keys - np.float32(n)).max(axis=1)
    chosen = None
    for radius in (2, 3, 99):
      sel = dist <= radius
      if np.count_nonzero(sel) < 4:
        continue
      src = keys[sel]
      if len(np.unique(src[:, 0])) > 1 and len(np.unique(src[:, 1])) > 1:
        chosen = sel
        break
    sets.append(chosen)
  idx = [t for t, sel in enumerate(sets) if sel is not None]
  if not idx:
    return pred, ju, jv
  m = max(int(np.count_nonzero(sets[t])) for t in idx)
  a = np.zeros((len(idx), 2 * m, 9))
  norm = np.zeros((len(idx), 3))  # mx, my, scale
  for r, t in enumerate(idx):
    src = keys[sets[t]].astype(np.float64)
    dst = vals[sets[t]].astype(np.float64)
    mean = dst.mean(axis=0)
    sc = np.sqrt(2.0) / (np.linalg.norm(dst - mean, axis=1).mean() + 1e-9)
    d = (dst - mean) * sc
    c = len(src)
    x, y, u, v = src[:, 0], src[:, 1], d[:, 0], d[:, 1]
    a[r, :c, 0], a[r, :c, 1], a[r, :c, 2] = x, y, 1
    a[r, :c, 6], a[r, :c, 7], a[r, :c, 8] = -u * x, -u * y, -u
    a[r, c : 2 * c, 3], a[r, c : 2 * c, 4], a[r, c : 2 * c, 5] = x, y, 1
    a[r, c : 2 * c, 6], a[r, c : 2 * c, 7], a[r, c : 2 * c, 8] = (
        -v * x, -v * y, -v,
    )
    norm[r] = (mean[0], mean[1], sc)
  h = np.linalg.svd(a)[2][:, -1, :].reshape(-1, 3, 3)
  t_inv = np.zeros((len(idx), 3, 3))
  t_inv[:, 0, 0] = t_inv[:, 1, 1] = 1.0 / norm[:, 2]
  t_inv[:, 0, 2], t_inv[:, 1, 2], t_inv[:, 2, 2] = norm[:, 0], norm[:, 1], 1
  h = t_inv @ h
  n = np.array([cand[t] for t in idx], np.float64)
  q = np.stack([n, n + [0.5, 0], n - [0.5, 0], n + [0, 0.5], n - [0, 0.5]],
               axis=1)  # (r, 5, 2)
  q = np.concatenate([q, np.ones(q.shape[:2] + (1,))], axis=2)
  q = np.einsum("rij,rkj->rki", h, q)
  with np.errstate(divide="ignore", invalid="ignore"):
    p = q[..., :2] / q[..., 2:3]
  pred[idx] = p[:, 0]
  ju[idx] = p[:, 1] - p[:, 2]
  jv[idx] = p[:, 3] - p[:, 4]
  return pred, ju, jv


def _grow(gray, blur, known, polarity, thr, max_extent=10):
 
  h, w = gray.shape
  for _ in range(30):
    keys = np.array(list(known.keys()), np.float32)
    vals = np.array(list(known.values()), np.float32)
    lo, hi = keys.min(axis=0), keys.max(axis=0)
    cand = set()
    for i, j in known:
      for n in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
        if n in known:
          continue
        if (
            max(hi[0], n[0]) - min(lo[0], n[0]) >= max_extent
            or max(hi[1], n[1]) - min(lo[1], n[1]) >= max_extent
        ):
          continue
        cand.add(n)
    if not cand:
      break
    cand = sorted(cand)

    pred, ju, jv = _predict_batch(keys, vals, cand)
    pred, ju, jv = (x.astype(np.float32) for x in (pred, ju, jv))
    cell = np.minimum(np.linalg.norm(ju, axis=1), np.linalg.norm(jv, axis=1))
    ok = (
        np.isfinite(pred).all(axis=1)
        & (cell >= 6)
        & (pred[:, 0] >= 3) & (pred[:, 0] < w - 3)
        & (pred[:, 1] >= 3) & (pred[:, 1] < h - 3)
    )

    # Verfeinern (Fenstergroesse abhaengig von der Feldgroesse)
    refined = pred.copy()
    wins = np.clip(np.round(np.nan_to_num(cell) * 0.22), 2, 7).astype(int)
    for win in np.unique(wins[ok]):
      sel = ok & (wins == win)
      p = pred[sel].reshape(-1, 1, 2).copy()
      cv.cornerSubPix(gray, p, (int(win), int(win)), (-1, -1), _CRIT)
      refined[sel] = p.reshape(-1, 2)
    ok &= np.linalg.norm(refined - pred, axis=1) <= 0.25 * cell

    sc = np.zeros(len(cand))
    if np.any(ok):
      sc[ok] = _saddle_local(blur, refined[ok], ju[ok], jv[ok])
    sc *= polarity * _parity(cand)

  
    added = 0
    for k, n in enumerate(cand):
      if ok[k] and sc[k] > thr:
        known[n] = refined[k]
        added += 1
    if added == 0:
      break
  return known


def _grow_from_seed(gray, blur, quad):

  checked = _check_seed(blur, quad)
  if checked is None:
    return None
  polarity, contrast = checked
  thr = max(0.3 * contrast, 4.0)
  known = {(int(l[0]), int(l[1])): q for l, q in zip(_UNIT_CELL, quad)}
  known = _grow(gray, blur, known, polarity, thr)
  if len(known) >= 6:
    # Kontrast aus allen Knoten neu schaetzen
    ks = list(known.keys())
    s = _saddle(blur, _fit_h(known), ks) * _parity(ks) * polarity
    if np.any(s > 0):
      contrast = float(np.median(s[s > 0]))
  return known, polarity, contrast


def _strip_evidence(blur, H, axis, l_range, c_range, polarity, contrast):

  lines = np.arange(*l_range, dtype=np.float32)
  cells = np.arange(*c_range, dtype=np.float32)
  u = np.array([0.15, 0.3, 0.5, 0.7, 0.85], np.float32)
  t = np.array([0.08, 0.18, 0.28], np.float32)
  out = []
  for side in (-1.0, 1.0):
    L, C, U, T = np.meshgrid(lines, cells, u, t, indexing="ij")
    a = L + side * T
    b = C + U
    pts = np.stack([a, b] if axis == 0 else [b, a], axis=-1).reshape(-1, 2)
    v = _sample(blur, _project(H, pts)).reshape(len(lines), len(cells), -1)
    v = np.median(v, axis=2)
    # lokaler Hochpass entlang der Linie: unabhaengig vom Helligkeitsverlauf
    vp = np.pad(v, ((0, 0), (1, 1)), mode="edge")
    v = v - 0.5 * (vp[:, :-2] + vp[:, 2:])
    cell_l = lines[:, None] + (0 if side > 0 else -1)
    sign = polarity * np.where((cell_l + cells[None, :]) % 2 == 0, 1.0, -1.0)
    out.append(np.clip(sign * v / (2.0 * contrast), -1.5, 1.5))
  return out[0], out[1]


def _select_window(blur, H, known, polarity, contrast):

  ks = np.array(list(known.keys()))
  lo, hi = ks.min(axis=0), ks.max(axis=0)

  def starts(a, b):
    if b - a <= 6:
      return range(b - 6, a + 1)
    return range(a, b - 5)

  i_lo, i_hi = int(lo[0]) - 9, int(hi[0]) + 10
  j_lo, j_hi = int(lo[1]) - 9, int(hi[1]) + 10

  nodes = [(i, j) for j in range(j_lo, j_hi) for i in range(i_lo, i_hi)]
  raw = _saddle(blur, H, nodes) * polarity * _parity(nodes) / contrast
  node_s = {n: float(np.clip(v, -1, 1)) for n, v in zip(nodes, raw)}
  for n in known:
    node_s[n] = 1.0

  
  ev = (
      _strip_evidence(blur, H, 0, (i_lo, i_hi), (j_lo, j_hi), polarity,
                      contrast),
      _strip_evidence(blur, H, 1, (j_lo, j_hi), (i_lo, i_hi), polarity,
                      contrast),
  )
  offs = ((i_lo, j_lo), (j_lo, i_lo))

  def axis_score(axis, l0):
    low, high = ev[axis]
    l_off, c_off = offs[axis]

    cs = slice(int(lo[1 - axis]) - 1 - c_off, int(hi[1 - axis]) + 1 - c_off)

    def side(arr, line):
      return float(np.mean(arr[line - l_off, cs]))

    def both(line):
      return 0.5 * (side(low, line) + side(high, line))

    inner = sum(both(L) for L in range(l0, l0 + 7))
    edge = side(high, l0 - 1) - max(side(low, l0 - 1), 0.0)
    edge += side(low, l0 + 7) - max(side(high, l0 + 7), 0.0)
    beyond = max(both(l0 - 2), 0.0) + max(both(l0 + 8), 0.0)
    return inner + edge - beyond

  best, best_score = None, -np.inf
  for i0 in starts(lo[0], hi[0]):
    for j0 in starts(lo[1], hi[1]):
      inner = sum(
          node_s[(i, j)] for i in range(i0, i0 + 7) for j in range(j0, j0 + 7)
      )
      ring = [(i, j0 - 1) for i in range(i0 - 1, i0 + 8)]
      ring += [(i, j0 + 7) for i in range(i0 - 1, i0 + 8)]
      ring += [(i0 - 1, j) for j in range(j0, j0 + 7)]
      ring += [(i0 + 7, j) for j in range(j0, j0 + 7)]
      outside = sum(max(node_s[n], 0.0) for n in ring)

      score = inner - outside + 8.0 * (axis_score(0, i0) + axis_score(1, j0))
      if score > best_score:
        best, best_score = (i0, j0), score
  return best


def detect_board(frame, max_tries=4):

  gray = _preprocess(frame)
  blur = cv.GaussianBlur(gray, (5, 5), 0).astype(np.float32)

  pts = _corner_candidates(gray, blur)
  if len(pts) < 7:
    return None


  best = None
  covered = np.zeros(len(pts), bool)
  tries = 0
  for quad in _seed_cells(pts):
    if covered[np.argmin(np.linalg.norm(pts - quad[0], axis=1))]:
      continue  # liegt in einem schon gefundenen Gitter
    res = _grow_from_seed(gray, blur, quad)
    if res is None:
      continue
    tries += 1
    if best is None or len(res[0]) > len(best[0]):
      best = res
    kp = np.array(list(res[0].values()))
    covered |= np.linalg.norm(pts[:, None] - kp[None], axis=2).min(axis=1) < 3
    if len(best[0]) >= 40 or tries >= max_tries:
      break
  if best is None or len(best[0]) < 6:
    return None
  known, polarity, contrast = best

 
  src = np.array(list(known.keys()), np.float32)
  dst = np.array(list(known.values()), np.float32)
  cell_px = _cell_size(_fit_h(known), tuple(src.mean(axis=0)))
  H, mask = cv.findHomography(src, dst, cv.RANSAC, max(2.0, 0.09 * cell_px))
  if H is None:
    return None
  known = {k: v for k, v, m in zip(known.keys(), dst, mask.ravel()) if m}
  H = _fit_h(known)
  if len(known) < 6 or H is None:
    return None

  i0, j0 = _select_window(blur, H, known, polarity, contrast)
  outer = [(i0 - 1, j0 - 1), (i0 + 7, j0 - 1), (i0 + 7, j0 + 7),
           (i0 - 1, j0 + 7)]
  n_inner = sum(1 for i, j in known if i0 <= i < i0 + 7 and j0 <= j < j0 + 7)
  return {
      "corners": order_points(_project(H, outer)),
      "inner": n_inner,
      "H": H,
      "window": (i0, j0),
      "known": known,
  }


def detect_board_corners(frame, min_inner=12):

  res = detect_board(frame)
  if res is None or res["inner"] < min_inner:
    return None
  return res["corners"]


def get_perspective_matrix(corners, size=800):
  dst = np.array(
      [[0, 0], [size - 1, 0], [size - 1, size - 1], [0, size - 1]],
      dtype=np.float32,
  )
  return cv.getPerspectiveTransform(corners.astype(np.float32), dst)


def draw_board_overlay(frame, corners, size=800, columns="abcdefgh", rows="87654321"):
  out = frame.copy()
  pts_int = corners.astype(np.int32).reshape((-1, 1, 2))
  cv.polylines(out, [pts_int], True, (0, 255, 0), 2)

  matrix = get_perspective_matrix(corners, size=size)
  inv_matrix = np.linalg.inv(matrix)
  cell = size // 8

  for r in range(8):
    for c in range(8):
      x1, y1 = c * cell, r * cell
      x2, y2 = (c + 1) * cell, (r + 1) * cell
      quad = np.array(
          [[[x1, y1], [x2, y1], [x2, y2], [x1, y2]]], dtype=np.float32
      )
      cam_quad = cv.perspectiveTransform(quad, inv_matrix)[0].astype(np.int32)
      cv.polylines(out, [cam_quad], True, (0, 255, 0), 1)
      cx = int(cam_quad[:, 0].mean())
      cy = int(cam_quad[:, 1].mean())
      cv.putText(
          out,
          f"{columns[c]}{rows[r]}",
          (cx - 10, cy + 4),
          cv.FONT_HERSHEY_SIMPLEX,
          0.35,
          (0, 255, 0),
          1,
      )

  return out
