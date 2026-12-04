"""
sonificARTE - projector view of the fan (Script TOP callbacks for TouchDesigner)
================================================================================

Gaz's `web_view`, cleaned up to work with floor_tracker.py. The original, as exported from
the .toe, is in from_toe/web_view_callbacks.py.

Draws the fan for the projector: the 4 lanes in faint colours, the lines and arcs, the cell
where each person stands lit in their colour, a dot at their feet, and the inner ring
flashing gold on VICTORY.

Install in td/sonificarte.toe:
    1. `web_view` is a Script TOP. Its callbacks DAT `web_view_callbacks` holds this file
       (File = scripts/web_view.py with Sync to File on, or paste the text).
    2. `script1_callbacks` holds floor_tracker.py: the fan's shape comes from its config
       (zones_config.json), so the picture always matches the zones that drive the sound.
    3. `execute1` -> onFrameStart: op('web_view').cook(force=True)
    4. `window1` (Window COMP) shows `web_view` on the projector.

Reads from `script1`: p{i}lane, p{i}ring, p{i}fx, p{i}fy, victory.
Setting in zones_config.json: web_view.mirror (true = flipped left-right).
"""

import math

import numpy as np

TRACKER_DAT = 'script1_callbacks'   # floor_tracker.py
POSITIONS_CHOP = 'script1'          # its output channels

W, H = 960, 540                     # output size in pixels; the projector scales it
COLOURS = {1: (1.0, 0.2, 0.2), 2: (0.2, 0.9, 0.3), 3: (0.25, 0.45, 1.0), 4: (1.0, 0.85, 0.15)}   # lane 1..4
GOLD = (1.0, 0.8, 0.3)
LINE_PX = 2.0                       # line thickness
DOT_PX = 14                         # radius of a person's dot


# ============================================================================
# Pure logic (tested in tests/test_web_view.py)
# ============================================================================

def shape_from_config(cfg):
    """The fan's shape from the tracker config: ring outer radii, angle range, number of lanes, mirror."""
    edges = cfg['zones']['sector_edges_deg']
    rings = cfg['zones']['ring_edges_m']
    return dict(radii=tuple(float(r) for r in rings[1:]), amin=float(edges[0]), amax=float(edges[-1]),
                lanes=len(edges) - 1, mirror=bool(cfg.get('web_view', {}).get('mirror', False)))


def people_from_channels(read):
    """read(name) -> channel value. Returns {lane: dict(present, fx, fy, lane, ring)} for lanes 1..4."""
    people = {}
    for i in range(1, 5):
        lane = int(read('p%dlane' % i))
        people[i] = dict(present=lane > 0, fx=read('p%dfx' % i), fy=read('p%dfy' % i),
                         lane=lane, ring=int(read('p%dring' % i)))
    return people


_cache = {}


def _build(shape):
    """Everything that doesn't change per frame, computed once per shape."""
    key = tuple(sorted(shape.items()))
    if _cache.get('key') == key:
        return _cache
    radii, amin, amax, lanes = shape['radii'], shape['amin'], shape['amax'], shape['lanes']
    rmax = radii[-1]
    scale = (H * 0.9) / rmax                 # pixels per floor unit
    ox, oy = W / 2.0, H * 0.05               # apex: bottom middle (row 0 is the bottom in TouchDesigner)
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    X = (xs - ox) / scale
    if shape['mirror']:
        X = -X
    Y = (ys - oy) / scale
    r = np.hypot(X, Y)
    ang = np.degrees(np.arctan2(X, Y))
    inside = (Y > 0) & (r <= rmax) & (ang >= amin) & (ang <= amax)
    width = (amax - amin) / lanes
    lane = np.clip(((ang - amin) // width).astype(int) + 1, 1, lanes)
    ring = np.full(r.shape, len(radii), int)
    for k in range(len(radii) - 1, -1, -1):
        ring[r <= radii[k]] = k + 1

    # lines: the lane edges, the ring arcs and a dot at the apex (anti-aliased)
    line = np.zeros(r.shape, np.float32)
    for k in range(lanes + 1):
        a = math.radians(amin + k * width)
        along = X * math.sin(a) + Y * math.cos(a)
        d = np.abs(X * math.cos(a) - Y * math.sin(a)) * scale
        line = np.maximum(line, np.where((along > 0) & (r <= rmax), np.clip(1 - (d - LINE_PX / 2), 0, 1), 0))
    on_arc = (Y > 0) & (ang >= amin - 0.5) & (ang <= amax + 0.5)
    for rr in radii:
        d = np.abs(r - rr) * scale
        line = np.maximum(line, np.where(on_arc, np.clip(1 - (d - LINE_PX / 2), 0, 1), 0))
    line = np.maximum(line, np.clip(1 - (r * scale - 10), 0, 1))

    base = np.zeros((H, W, 4), np.float32)
    base[..., :3] = 0.03
    base[..., 3] = 1.0
    for ln in range(1, lanes + 1):
        base[inside & (lane == ln), :3] += np.array(COLOURS.get(ln, (0.5, 0.5, 0.5)), np.float32) * 0.10

    lane_idx = {ln: np.flatnonzero(inside & (lane == ln)) for ln in range(1, lanes + 1)}
    cell_idx = {(ln, rg): np.flatnonzero(inside & (lane == ln) & (ring == rg))
                for ln in range(1, lanes + 1) for rg in range(1, len(radii) + 1)}
    line_idx = np.flatnonzero(line > 0)
    _cache.clear()
    _cache.update(key=key, scale=scale, ox=ox, oy=oy, mirror=shape['mirror'], base=base,
                  lane_idx=lane_idx, cell_idx=cell_idx,
                  ring1_idx=np.concatenate([cell_idx[(ln, 1)] for ln in range(1, lanes + 1)]),
                  line_idx=line_idx, line_a=line.ravel()[line_idx][:, None])
    return _cache


def render(shape, people, victory, t):
    """H x W x 4 float32 image, row 0 = bottom (as TouchDesigner wants it)."""
    g = _build(shape)
    img = g['base'].copy()
    rgb = img.reshape(-1, 4)[:, :3]

    for p in people.values():
        if p['present'] and p['ring'] > 0 and p['lane'] in g['lane_idx']:
            c = np.array(COLOURS.get(p['lane'], (1, 1, 1)), np.float32)
            rgb[g['lane_idx'][p['lane']]] += c * 0.12
            rgb[g['cell_idx'][(p['lane'], p['ring'])]] += c * 0.35

    if victory:
        pulse = 0.55 + 0.25 * math.sin(t * 6.0)
        ri = g['ring1_idx']
        rgb[ri] = rgb[ri] * (1 - pulse) + np.array(GOLD, np.float32) * pulse

    lc = np.array(GOLD if victory else (0.9, 0.9, 0.9), np.float32)
    li, la = g['line_idx'], g['line_a']
    rgb[li] = rgb[li] * (1 - la) + lc * la

    R = DOT_PX + 5
    for p in people.values():
        if not p['present']:
            continue
        px = g['ox'] + (-p['fx'] if g['mirror'] else p['fx']) * g['scale']
        py = g['oy'] + p['fy'] * g['scale']
        x0, x1 = int(max(0, px - R)), int(min(W, px + R + 1))
        y0, y1 = int(max(0, py - R)), int(min(H, py + R + 1))
        if x0 >= x1 or y0 >= y1:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        d = np.hypot(xx - px, yy - py)
        box = img[y0:y1, x0:x1, :3]
        edge = np.clip(1 - np.abs(d - DOT_PX - 2) + 1, 0, 1)[..., None]
        fill = np.clip(DOT_PX - d, 0, 1)[..., None]
        box[:] = box * (1 - edge) + edge
        box[:] = box * (1 - fill) + np.array(COLOURS.get(p['lane'], (1, 1, 1)), np.float32) * fill

    np.minimum(img, 1.0, out=img)
    return img


# ============================================================================
# TouchDesigner side (uses TD globals: op, mod, absTime)
# ============================================================================

def onCook(scriptOp):
    shape = shape_from_config(mod(TRACKER_DAT).current_config())     # noqa: F821  (TD global)
    pos = op(POSITIONS_CHOP)                                        # noqa: F821

    def read(name):
        c = pos[name] if pos is not None else None
        return c.eval() if c is not None else 0.0

    scriptOp.copyNumpyArray(render(shape, people_from_channels(read), read('victory') > 0.5,
                                   absTime.seconds))                # noqa: F821
    return
