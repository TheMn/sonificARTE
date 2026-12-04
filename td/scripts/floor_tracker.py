"""
sonificARTE - floor tracker (Script CHOP callbacks for TouchDesigner)
=====================================================================

A drop-in for Gaz's v4 tracker ("v4, no markers"), for the Script CHOP `script1`.
Same idea, same commands, same output channels, but kept in the repo and tested.
Needs only numpy, which TouchDesigner ships with.

How it works, every frame:
    camera (`res1`) -> compare with the empty floor -> changed pixels
    -> the bottom edges of changed shapes = feet; the nearest feet in each lane = that lane's person
    -> floor position (4 taped markers, a homography) -> lane 1..4 and ring 1..3
    -> channels vol1..vol4, victory, ... -> lag1 -> the audio volumes.
The lane is the person: whoever stands in lane i plays person{i}. One person per lane.

Install in td/sonificarte.toe:
    1. `script1_callbacks`: set File = scripts/floor_tracker.py and turn Sync to File on
       (or paste this file's text into it).
    2. `script1` reads `res1` by name, so it needs no input wire.
    3. `execute1` -> onFrameStart: op('script1').cook(force=True)
    4. Optional debug view: a Script TOP `debug_view` whose callbacks hold
           def onCook(scriptOp):
               scriptOp.copyNumpyArray(mod('script1_callbacks').debug_image())
               return
       and op('debug_view').cook(force=True) in execute1's onFrameStart, or it won't redraw.

In the room (Textport):
    op('/project1/script1_callbacks').module.capture_background()       # everyone out of view
    op('/project1/script1_callbacks').module.record_point(1, -2, 1)     # one person on marker M1, then M2..M4
    op('/project1/script1_callbacks').module.record_point(2, 2, 1)
    op('/project1/script1_callbacks').module.record_point(3, 2, 3)
    op('/project1/script1_callbacks').module.record_point(4, -2, 3)
The calibration is saved in zones_config.json (shared with zone_tracker.py) and the empty
floor in background_floor.npy, so both survive a restart.

Output channels (one sample each), i = 1..4:
    vol{i}       0..1  volume for person{i}: the ring's level, 0 when lane i is empty
    victory      0/1   every lane is occupied (rule in zones_config.json: "inner_ring" or "any_ring")
    count        int   how many lanes are occupied
    p{i}lane     int   i when lane i is occupied, else 0
    p{i}ring     int   ring of the person in lane i (1 = nearest the screen), 0 = empty
    p{i}fx, p{i}fy     their floor position in floor units, 0 when empty
    changed      0..1  share of the fan that differs from the empty floor (about 0 on an empty floor)
    calibrated   0/1   4 marker points are recorded
    background   0/1   the empty floor has been captured

Floor coordinates are the same as in zone_tracker.py: floor tiles, origin = apex C,
+x = right as seen from the screen (the visitor's left), +y = into the room.
Lane 1 is on the left as seen from the screen. Tunable numbers live in zones_config.json.
"""

import json
import math
import os

import numpy as np

# ----------------------------------------------------------------------------
# Names in Gaz's network
# ----------------------------------------------------------------------------
CAMERA_TOP = 'res1'                     # small camera image (320 x 180) that the tracker reads
FRAME_TOP = 'ndiin1'                    # full-size camera image, for save_frame()
CONFIG_FILE = 'zones_config.json'
BACKGROUND_FILE = 'background_floor.npy'
CALIBRATION_FRAME_FILE = 'calibration_frame.png'

# ----------------------------------------------------------------------------
# Defaults (zones_config.json overrides any of these)
# ----------------------------------------------------------------------------
DEFAULT_CONFIG = {
    "calibration": {
        "image_points": [],             # normalised 0..1, origin top-left; filled by record_point()
        "floor_points_m": [[-2.0, 1.0], [2.0, 1.0], [2.0, 3.0], [-2.0, 3.0]],
        "recorded": {},                 # record_point() results so far: {"1": [u, v], ...}
    },
    "zones": {
        "sector_edges_deg": [-60, -30, 0, 30, 60],
        "ring_edges_m": [0.0, 1.3, 2.7, 4.0],
    },
    "volume": {
        "mode": "rings",
        "near": 1.0,
        "far": 0.3,
        "ring_levels": [1.0, 0.6, 0.3],
    },
    "timing": {
        "enter_s": 0.3,                 # someone must be seen this long before a lane turns on
        "leave_s": 1.0,                 # a lane stays on this long after they disappear
    },
    "victory": {
        "rule": "inner_ring",           # "inner_ring" (Gaz's v4) or "any_ring"
    },
    "web_view": {
        "mirror": False,                # True = flip the projector view left-right, like a mirror for the visitors
    },
    "background": {                     # pixel counts are for the 320 x 180 image from res1
        "diff_threshold": 0.12,         # raise (0.18) if the empty floor shows changes, lower (0.08) if people are missed
        "normalize_brightness": True,   # cancels changes in overall light, e.g. the painting changing colour
        "min_neighbors": 5,             # of the 9 pixels around a changed pixel; removes speckle
        "edge_rows": 3,                 # a foot edge has this many unchanged pixels below it
        "min_foot_pixels": 4,           # foot-edge pixels needed to count as a person
        "link_px": 2,                   # foot-edge pixels this close belong to the same feet
        "max_edge_pixels": 4000,        # more foot-edge pixels than this = unusable image, report nobody
    },
}


# ============================================================================
# Pure logic (no TouchDesigner needed: tested in tests/test_floor_tracker.py)
# ============================================================================

def merge_config(base, override):
    out = {}
    for key, value in base.items():
        if isinstance(value, dict):
            out[key] = merge_config(value, override.get(key, {}) if isinstance(override.get(key), dict) else {})
        else:
            out[key] = override.get(key, value)
    for key, value in override.items():
        if key not in out:
            out[key] = value
    return out


def load_config(path):
    """Returns (config, error message or None). A missing or broken file gives the defaults."""
    if not os.path.exists(path):
        return merge_config(DEFAULT_CONFIG, {}), 'no %s found' % os.path.basename(path)
    try:
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        return merge_config(DEFAULT_CONFIG, {}), 'cannot read %s: %s' % (os.path.basename(path), e)
    return merge_config(DEFAULT_CONFIG, data), None


def _normalising_transform(pts):
    c = pts.mean(axis=0)
    d = np.sqrt(((pts - c) ** 2).sum(axis=1)).mean()
    s = math.sqrt(2) / d if d > 1e-12 else 1.0
    return np.array([[s, 0, -s * c[0]], [0, s, -s * c[1]], [0, 0, 1.0]])


def homography(src, dst):
    """3x3 matrix mapping src points to dst points (4 or more pairs), or None if degenerate."""
    src = np.asarray(src, dtype=np.float64).reshape(-1, 2)
    dst = np.asarray(dst, dtype=np.float64).reshape(-1, 2)
    if len(src) < 4 or len(src) != len(dst):
        return None
    Ts, Td = _normalising_transform(src), _normalising_transform(dst)
    s = (Ts @ np.c_[src, np.ones(len(src))].T).T
    d = (Td @ np.c_[dst, np.ones(len(dst))].T).T
    rows = []
    for (x, y, _), (u, v, _) in zip(s, d):
        rows.append([-x, -y, -1, 0, 0, 0, u * x, u * y, u])
        rows.append([0, 0, 0, -x, -y, -1, v * x, v * y, v])
    _, sv, vt = np.linalg.svd(np.array(rows))
    if sv[-2] < 1e-8 * sv[0]:
        return None
    Hn = vt[-1].reshape(3, 3)
    H = np.linalg.inv(Td) @ Hn @ Ts
    H = H / np.linalg.norm(H)
    if abs(np.linalg.det(H)) < 1e-9:
        return None
    # three markers on one line still give a solution, but a useless one: check it reproduces the points
    p = (H @ np.c_[src, np.ones(len(src))].T).T
    if np.any(np.abs(p[:, 2]) < 1e-12):
        return None
    if np.abs(p[:, :2] / p[:, 2:3] - dst).max() > 1e-3 * max(1.0, np.abs(dst).max()):
        return None
    return H


def apply_homography(H, pts):
    """Nx2 points -> (Nx2 mapped points, N projective w)."""
    pts = np.asarray(pts, dtype=np.float64).reshape(-1, 2)
    p = (H @ np.c_[pts, np.ones(len(pts))].T).T
    w = p[:, 2]
    safe = np.where(np.abs(w) < 1e-12, 1e-12, w)
    return p[:, :2] / safe[:, None], w


def calibration_points(cal):
    """(image_points, floor_points) from the config: image_points if set, else complete record_point() results."""
    floor = [list(p) for p in cal.get('floor_points_m', [])]
    image = [list(p) for p in cal.get('image_points', []) if p is not None]
    if len(image) >= 4 and len(image) == len(floor):
        return image, floor
    rec = cal.get('recorded', {}) or {}
    if len(floor) >= 4 and all(str(k + 1) in rec for k in range(len(floor))):
        return [list(rec[str(k + 1)]) for k in range(len(floor))], floor
    return [], floor


class FloorGeometry:
    """For every pixel of a W x H image: its floor position, lane (1..n, 0 = outside) and ring (1..m, 0 = outside)."""

    def __init__(self, zones_cfg, image_points, floor_points, width, height):
        self.width, self.height = width, height
        self.ok = False
        self.error = None
        self.image_points = [list(p) for p in image_points]
        self.lane_map = np.zeros((height, width), np.int8)
        self.ring_map = np.zeros((height, width), np.int8)
        self.floor_x = np.zeros((height, width), np.float32)
        self.floor_y = np.zeros((height, width), np.float32)
        if len(image_points) < 4:
            self.error = 'not calibrated: record the 4 markers'
            return
        H = homography(image_points, floor_points)
        if H is None:
            self.error = 'calibration points are degenerate (3 of them on one line?)'
            return
        self.H = H
        self.H_inv = np.linalg.inv(H)
        # the markers are in front of the camera; pixels whose w has the other sign are above the horizon
        _, w_cal = apply_homography(H, image_points)
        front = np.sign(np.median(w_cal)) or 1.0

        cols, rows = np.meshgrid(np.arange(width), np.arange(height))
        uv = np.c_[(cols.ravel() + 0.5) / width, (rows.ravel() + 0.5) / height]
        xy, w = apply_homography(H, uv)
        x = xy[:, 0].reshape(height, width)
        y = xy[:, 1].reshape(height, width)
        in_front = (w * front > 0).reshape(height, width)
        self.floor_x = x.astype(np.float32)
        self.floor_y = y.astype(np.float32)

        edges = np.asarray(zones_cfg['sector_edges_deg'], dtype=np.float64)
        rings = np.asarray(zones_cfg['ring_edges_m'], dtype=np.float64)
        angle = np.degrees(np.arctan2(x, y))
        dist = np.hypot(x, y)
        sector = np.searchsorted(edges, angle, side='right')          # 1..n inside the fan
        ring = np.searchsorted(rings, dist, side='right')
        inside = in_front & (sector >= 1) & (sector < len(edges)) & (ring >= 1) & (ring < len(rings))
        self.lane_map = np.where(inside, sector, 0).astype(np.int8)
        self.ring_map = np.where(inside, ring, 0).astype(np.int8)
        self.n_lanes = len(edges) - 1
        self.ok = True

    def floor_to_pixel(self, x, y):
        """(col, row) of a floor point, or None if it is off the image."""
        if not self.ok:
            return None
        (u, v), = apply_homography(self.H_inv, [[x, y]])[0]
        c, r = int(u * self.width), int(v * self.height)
        if 0 <= c < self.width and 0 <= r < self.height:
            return c, r
        return None


def _box_count(mask):
    """Number of set pixels in each pixel's 3x3 neighbourhood (itself included)."""
    m = np.pad(mask.astype(np.int16), 1)
    h, w = mask.shape
    total = np.zeros((h, w), np.int16)
    for dr in range(3):
        for dc in range(3):
            total += m[dr:dr + h, dc:dc + w]
    return total


def change_mask(frame, background, bg_cfg, region=None):
    """Bool mask of pixels that differ from the empty floor. frame/background: H x W x 3 floats, top-down."""
    f = frame.astype(np.float32)
    b = background.astype(np.float32)
    if bg_cfg.get('normalize_brightness', True):
        ref = region if region is not None and region.sum() >= 50 else np.ones(f.shape[:2], bool)
        gain = np.median(b[ref], axis=0) / np.maximum(np.median(f[ref], axis=0), 1e-3)
        f = f * gain.astype(np.float32)
    diff = np.abs(f - b).max(axis=2)
    mask = diff > float(bg_cfg['diff_threshold'])
    return mask & (_box_count(mask) >= int(bg_cfg['min_neighbors']))


def foot_edges(mask, edge_rows):
    """Changed pixels with no changed pixel in the edge_rows rows below them: the bottoms of shapes."""
    below = np.zeros_like(mask)
    for s in range(1, int(edge_rows) + 1):
        below[:-s] |= mask[s:]
    return mask & ~below


def foot_blobs(edges, min_pixels, link_px=2, max_pixels=4000):
    """Groups foot-edge pixels that lie within link_px of each other.

    Returns [(rows, cols), ...] for groups of at least min_pixels, lowest (nearest) group first.
    Returns [] when more than max_pixels pixels changed: then the image is unusable
    (a light change, a moved camera) and it is safer to report nobody.
    """
    rr, cc = np.nonzero(edges)
    n = len(rr)
    if n == 0 or n > max_pixels:
        return []
    rows, cols = rr.tolist(), cc.tolist()
    index = {(r, c): i for i, (r, c) in enumerate(zip(rows, cols))}
    parent = list(range(n))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    link = int(link_px)
    for i in range(n):
        r, c = rows[i], cols[i]
        for dr in range(0, link + 1):
            for dc in range(-link, link + 1):
                if dr == 0 and dc <= 0:
                    continue
                j = index.get((r + dr, c + dc))
                if j is not None:
                    a, b = find(i), find(j)
                    if a != b:
                        parent[a] = b
    groups = {}
    for i in range(n):
        groups.setdefault(find(i), []).append(i)
    blobs = []
    for members in groups.values():
        if len(members) >= min_pixels:
            m = np.array(members)
            blobs.append((rr[m], cc[m]))
    blobs.sort(key=lambda b: -int(b[0].max()))
    return blobs


def foot_pixel(rows, cols):
    """(row, col) of a blob's foot: its lowest row, at the column nearest the blob's middle."""
    low = int(rows.max())
    candidates = cols[rows == low]
    col = int(candidates[np.argmin(np.abs(candidates - np.median(cols)))])
    return low, col


def detect_lanes(edges, geom, bg_cfg):
    """{lane: (ring, floor x, floor y, row, col)} for the nearest person in each lane.

    Each foot blob belongs to one lane only, the lane holding most of its pixels,
    so a person standing on a lane line doesn't switch on two lanes.
    """
    min_pixels = int(bg_cfg['min_foot_pixels'])
    found = {}
    for rows, cols in foot_blobs(edges, min_pixels, bg_cfg['link_px'], bg_cfg['max_edge_pixels']):
        lanes = geom.lane_map[rows, cols]
        inside = lanes > 0
        if inside.sum() < min_pixels:
            continue
        lane = int(np.bincount(lanes[inside]).argmax())
        if lane in found:
            continue                       # blobs come lowest first: the nearest person already won
        sel = lanes == lane
        r, c = foot_pixel(rows[sel], cols[sel])
        found[lane] = (int(geom.ring_map[r, c]), float(geom.floor_x[r, c]), float(geom.floor_y[r, c]), r, c)
    return found


def volume_for(volume_cfg, zones_cfg, ring, dist):
    if volume_cfg.get('mode') == 'rings':
        levels = volume_cfg['ring_levels']
        return float(levels[min(max(ring, 1), len(levels)) - 1])
    rings = zones_cfg['ring_edges_m']
    inner, outer = rings[0], rings[-1]
    t = 0.0 if outer <= inner else min(max((dist - inner) / (outer - inner), 0.0), 1.0)
    return float(volume_cfg['near'] + (volume_cfg['far'] - volume_cfg['near']) * t)


class LaneState:
    """Debounces each lane: on after enter_s of detections, off after leave_s without."""

    def __init__(self, n_lanes):
        self.n = n_lanes
        self.reset()

    def reset(self):
        self.on = [False] * self.n
        self.seen_for = [0.0] * self.n
        self.missing_for = [0.0] * self.n
        self.last = [None] * self.n

    def update(self, detections, dt, timing):
        dt = max(0.0, min(dt, 0.5))
        for i in range(self.n):
            d = detections.get(i + 1)
            if d is not None:
                self.seen_for[i] += dt
                self.missing_for[i] = 0.0
                self.last[i] = d
                if self.seen_for[i] >= timing['enter_s']:
                    self.on[i] = True
            else:
                self.seen_for[i] = 0.0
                self.missing_for[i] += dt
                if not self.on[i] or self.missing_for[i] >= timing['leave_s']:
                    self.on[i] = False
                    self.last[i] = None


def output_channels(state, cfg, changed, calibrated, has_background):
    """[(name, value), ...] in the order the Script CHOP outputs them."""
    vols, people = [], []
    for i in range(state.n):
        if state.on[i] and state.last[i] is not None:
            ring, fx, fy = state.last[i][:3]
            vols.append(volume_for(cfg['volume'], cfg['zones'], ring, math.hypot(fx, fy)))
            people.append((i + 1, ring, fx, fy))
        else:
            vols.append(0.0)
            people.append((0, 0, 0.0, 0.0))
    count = sum(1 for p in people if p[0])
    if cfg['victory'].get('rule') == 'any_ring':
        victory = count == state.n
    else:
        victory = count == state.n and all(p[1] == 1 for p in people)
    out = [('vol%d' % (i + 1), v) for i, v in enumerate(vols)]
    out += [('victory', 1.0 if victory else 0.0), ('count', float(count))]
    for i, (lane, ring, fx, fy) in enumerate(people):
        n = i + 1
        out += [('p%dlane' % n, float(lane)), ('p%dring' % n, float(ring)),
                ('p%dfx' % n, round(fx, 3)), ('p%dfy' % n, round(fy, 3))]
    out += [('changed', round(float(changed), 4)), ('calibrated', 1.0 if calibrated else 0.0),
            ('background', 1.0 if has_background else 0.0)]
    return out


LANE_COLORS = np.array([(0.90, 0.24, 0.20), (0.94, 0.59, 0.16), (0.94, 0.82, 0.20), (0.27, 0.47, 0.90)], np.float32)


def render_debug(frame, mask, geom, state):
    """Top-down RGB debug picture: camera in grey, changes in red, fan outlines in yellow, feet in lane colours."""
    grey = frame.mean(axis=2, keepdims=True) * 0.6
    out = np.repeat(grey, 3, axis=2).astype(np.float32)
    if mask is not None:
        out[mask] = (0.9, 0.1, 0.1)
    if geom is not None and geom.ok:
        lane, ring = geom.lane_map, geom.ring_map
        border = np.zeros(lane.shape, bool)
        for a in (lane, ring):
            border[:, 1:] |= a[:, 1:] != a[:, :-1]
            border[1:, :] |= a[1:, :] != a[:-1, :]
        out[border] = (1.0, 0.9, 0.0)
        h, w = lane.shape
        for u, v in geom.image_points:
            c, r = int(u * w), int(v * h)
            out[max(0, r - 3):r + 4, min(max(c, 0), w - 1)] = (1.0, 0.2, 1.0)
            out[min(max(r, 0), h - 1), max(0, c - 3):c + 4] = (1.0, 0.2, 1.0)
    if state is not None:
        for i, last in enumerate(state.last):
            if last is None:
                continue
            r, c = last[3], last[4]
            color = LANE_COLORS[i % len(LANE_COLORS)] if state.on[i] else (0.2, 1.0, 0.2)
            out[max(0, r - 2):r + 3, max(0, c - 2):c + 3] = color
    return out


# ============================================================================
# TouchDesigner side (uses TD globals: op, project, absTime)
# ============================================================================

_cfg = None
_cfg_mtime = None
_cfg_error = None
_next_cfg_check = 0.0
_geom = None
_geom_key = None
_state = None
_background = None
_bg_checked = False
_last_frame = None
_last_mask = None
_last_time = None


def _project_path(name):
    return os.path.join(project.folder, name)               # noqa: F821  (TD global)


def _read_frame(delayed=True):
    """Camera image as top-down H x W x 3 floats, or None."""
    top = op(CAMERA_TOP)                                     # noqa: F821
    if top is None:
        return None
    img = top.numpyArray(delayed=delayed)
    if img is None:
        return None
    return np.ascontiguousarray(np.clip(img[::-1, :, :3], 0.0, 1.0).astype(np.float32))


def _refresh_config(now, force=False):
    global _cfg, _cfg_mtime, _cfg_error, _next_cfg_check, _geom_key
    if not force and _cfg is not None and now < _next_cfg_check:
        return
    _next_cfg_check = now + 1.0
    path = _project_path(CONFIG_FILE)
    mtime = os.path.getmtime(path) if os.path.exists(path) else None
    if not force and _cfg is not None and mtime == _cfg_mtime:
        return
    _cfg_mtime = mtime
    _cfg, _cfg_error = load_config(path)
    _geom_key = None                                         # rebuild the floor geometry


def _ensure_geometry(width, height):
    global _geom, _geom_key, _state
    image, floor = calibration_points(_cfg['calibration'])
    key = (width, height, json.dumps(image), json.dumps(floor), json.dumps(_cfg['zones']))
    if key != _geom_key:
        _geom = FloorGeometry(_cfg['zones'], image, floor, width, height)
        _geom_key = key
        n = len(_cfg['zones']['sector_edges_deg']) - 1
        if _state is None or _state.n != n:
            _state = LaneState(n)


def _ensure_background(shape):
    global _background, _bg_checked
    if _background is not None and _background.shape != shape:
        print('sonificARTE: the camera size changed, capture the empty floor again')
        _background = None
    if _background is None and not _bg_checked:
        _bg_checked = True
        path = _project_path(BACKGROUND_FILE)
        if os.path.exists(path):
            bg = np.load(path)
            if bg.shape == shape:
                _background = bg
                print('sonificARTE: loaded the empty floor from', BACKGROUND_FILE)


def capture_background():
    """Remember the empty floor. Everyone must be out of the camera view."""
    global _background, _bg_checked
    frame = _read_frame(delayed=False)
    if frame is None:
        print('sonificARTE: no image from %s, is the camera running?' % CAMERA_TOP)
        return
    _background = frame
    _bg_checked = True
    np.save(_project_path(BACKGROUND_FILE), frame)
    if _state is not None:
        _state.reset()
    print('sonificARTE: empty floor captured (%d x %d)' % (frame.shape[1], frame.shape[0]))


def record_point(n, x, y):
    """One person stands on marker n at floor point (x, y), everyone else out of view."""
    frame = _read_frame(delayed=False)
    if frame is None or _background is None:
        print('sonificARTE: run capture_background() first, with the camera running')
        return
    bg = _cfg['background'] if _cfg else DEFAULT_CONFIG['background']
    edges = foot_edges(change_mask(frame, _background, bg), bg['edge_rows'])
    blobs = foot_blobs(edges, bg['min_foot_pixels'], bg['link_px'], bg['max_edge_pixels'])
    if not blobs:
        print('sonificARTE: nobody found. Is the person in view? Try a lower diff_threshold.')
        return
    if len(blobs) > 2:
        print('sonificARTE: warning, %d shapes changed. Is only one person in view?' % len(blobs))
    r, c = foot_pixel(*blobs[0])
    h, w = frame.shape[:2]
    u, v = round((c + 0.5) / w, 5), round((r + 0.5) / h, 5)

    path = _project_path(CONFIG_FILE)
    data = {}
    if os.path.exists(path):
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    cal = data.setdefault('calibration', {})
    floor = cal.setdefault('floor_points_m', [list(p) for p in DEFAULT_CONFIG['calibration']['floor_points_m']])
    while len(floor) < n:
        floor.append([0.0, 0.0])
    floor[n - 1] = [float(x), float(y)]
    rec = cal.setdefault('recorded', {})
    rec[str(n)] = [u, v]
    cal['image_points'] = []
    image, _ = calibration_points(cal)
    cal['image_points'] = image
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)
        f.write('\n')
    _refresh_config(0.0, force=True)
    missing = [k + 1 for k in range(len(floor)) if str(k + 1) not in rec]
    print('sonificARTE: marker %d at floor (%g, %g) = image (%.3f, %.3f).' % (n, x, y, u, v),
          'Still to record: %s' % missing if missing else 'All markers recorded, zones are live.')


def reset_calibration():
    """Forget the recorded markers (the floor points stay)."""
    path = _project_path(CONFIG_FILE)
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    data.setdefault('calibration', {})['recorded'] = {}
    data['calibration']['image_points'] = []
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)
        f.write('\n')
    _refresh_config(0.0, force=True)
    print('sonificARTE: calibration cleared')


def save_frame():
    """Save the full camera image to calibration_frame.png (for tools/calibrate_zones.py)."""
    path = _project_path(CALIBRATION_FRAME_FILE)
    op(FRAME_TOP).save(path)                                 # noqa: F821
    print('sonificARTE: saved', path)


def current_config():
    """The config this tracker is using now (web_view.py reads the fan shape from it)."""
    return _cfg if _cfg is not None else merge_config(DEFAULT_CONFIG, {})


def debug_image():
    """RGBA image for a debug Script TOP (bottom-up, as TouchDesigner wants it)."""
    if _last_frame is None:
        return np.zeros((180, 320, 4), np.float32)
    rgb = render_debug(_last_frame, _last_mask, _geom, _state)[::-1]
    return np.ascontiguousarray(np.dstack([rgb, np.ones(rgb.shape[:2], np.float32)]))


def onSetupParameters(scriptOp):
    page = scriptOp.appendCustomPage('sonificARTE')
    page.appendPulse('Capturebg', label='Capture empty floor')
    page.appendPulse('Saveframe', label='Save camera frame')
    page.appendPulse('Resetlanes', label='Reset lanes')


def onPulse(par):
    if par.name == 'Capturebg':
        capture_background()
    elif par.name == 'Saveframe':
        save_frame()
    elif par.name == 'Resetlanes' and _state is not None:
        _state.reset()


def onCook(scriptOp):
    global _last_frame, _last_mask, _last_time
    scriptOp.clear()
    scriptOp.numSamples = 1

    now = absTime.seconds                                    # noqa: F821
    dt = 0.0 if _last_time is None else now - _last_time
    _last_time = now
    _refresh_config(now)

    frame = _read_frame()
    detections, changed = {}, 0.0
    if frame is not None:
        h, w = frame.shape[:2]
        _ensure_geometry(w, h)
        _ensure_background(frame.shape)
        _last_frame = frame
        _last_mask = None
        if _background is not None:
            region = _geom.lane_map > 0 if _geom.ok else None
            mask = change_mask(frame, _background, _cfg['background'], region)
            _last_mask = mask
            changed = float(mask[region].mean()) if region is not None and region.any() else float(mask.mean())
            if _geom.ok:
                detections = detect_lanes(foot_edges(mask, _cfg['background']['edge_rows']), _geom,
                                          _cfg['background'])
    elif _state is None:
        return

    _state.update(detections, dt, _cfg['timing'])
    for name, value in output_channels(_state, _cfg, changed, _geom is not None and _geom.ok,
                                       _background is not None):
        scriptOp.appendChan(name)[0] = value
    return
