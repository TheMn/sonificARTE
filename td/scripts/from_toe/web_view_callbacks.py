# Script TOP callbacks - live "spider web" picture for the projector.
# Paste into the callbacks DAT of a Script TOP named "web_view".
# Reads the web shape from script1_callbacks (v3) and positions from script1,
# so it always matches the sound logic.
#
# Also add this line inside onFrameStart in execute1:
#     op('web_view').cook(force=True)

import numpy as np
import math

W, H = 960, 540                  # output size (pixels) - the projector scales it up
LOGIC = 'script1_callbacks'      # the v3 volume script (for the web shape)
POS_CHOP = 'script1'             # gives p1fx p1fy p1lane p1ring, victory
CAM_CHOP = 'script_camera'       # gives p1present ...

# person colours (should match the bibs): red, green, blue, yellow
COLOURS = {1: (1.0, 0.2, 0.2), 2: (0.2, 0.9, 0.3),
           3: (0.25, 0.45, 1.0), 4: (1.0, 0.85, 0.15)}
GOLD = (1.0, 0.8, 0.3)
LINE_PX = 2.0                    # line thickness
DOT_PX = 14                      # size of a person's dot

_cache = {}


def _build(radii, amin, amax, lanes, lane_of_person):
    """Everything that does not change per frame is computed once here."""
    key = (tuple(radii), amin, amax, lanes, tuple(sorted(lane_of_person.items())))
    if _cache.get('key') == key:
        return _cache
    rmax = radii[-1]
    scale = (H * 0.9) / rmax                 # pixels per metre
    ox, oy = W / 2.0, H * 0.05               # web centre (bottom middle)
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    X = (xs - ox) / scale
    Y = (ys - oy) / scale
    r = np.hypot(X, Y)
    ang = np.degrees(np.arctan2(X, Y))
    inside = (Y > 0) & (r <= rmax) & (ang >= amin) & (ang <= amax)
    width = (amax - amin) / lanes
    lane = np.clip(((ang - amin) // width).astype(int) + 1, 1, lanes)
    ring = np.full(r.shape, len(radii), int)
    for k in range(len(radii) - 1, -1, -1):
        ring[r <= radii[k]] = k + 1

    # lines: radial edges + ring arcs + centre dot (anti-aliased alpha)
    line = np.zeros(r.shape, np.float32)
    for k in range(lanes + 1):
        a = math.radians(amin + k * width)
        along = X * math.sin(a) + Y * math.cos(a)
        d = np.abs(X * math.cos(a) - Y * math.sin(a)) * scale
        m = (along > 0) & (r <= rmax)
        line = np.maximum(line, np.where(m, np.clip(1 - (d - LINE_PX / 2), 0, 1), 0))
    angm = (Y > 0) & (ang >= amin - 0.5) & (ang <= amax + 0.5)
    for rr in radii:
        d = np.abs(r - rr) * scale
        line = np.maximum(line, np.where(angm, np.clip(1 - (d - LINE_PX / 2), 0, 1), 0))
    line = np.maximum(line, np.clip(1 - (r * scale - 10), 0, 1))

    # static background: dark + faint lane colours
    owner = {v: k for k, v in lane_of_person.items()}
    base = np.zeros((H, W, 4), np.float32)
    base[..., :3] = 0.03
    base[..., 3] = 1.0
    for ln in range(1, lanes + 1):
        c = COLOURS.get(owner.get(ln), (0.5, 0.5, 0.5))
        base[inside & (lane == ln), :3] += np.array(c, np.float32) * 0.10

    # pixel index lists (flat) for fast per-frame drawing
    flat = lambda m: np.flatnonzero(m)
    lane_idx = {ln: flat(inside & (lane == ln)) for ln in range(1, lanes + 1)}
    cell_idx = {(ln, rg): flat(inside & (lane == ln) & (ring == rg))
                for ln in range(1, lanes + 1) for rg in range(1, len(radii) + 1)}
    line_idx = flat(line > 0)
    line_a = line.ravel()[line_idx][:, None]

    _cache.clear()
    _cache.update(key=key, scale=scale, ox=ox, oy=oy, base=base,
                  lane_idx=lane_idx, cell_idx=cell_idx, ring1_idx=np.concatenate(
                      [cell_idx[(ln, 1)] for ln in range(1, lanes + 1)]),
                  line_idx=line_idx, line_a=line_a)
    return _cache


def render(shape, people, victory, t):
    """shape: dict(radii, amin, amax, lanes, lane_of_person)
       people: {i: dict(present, fx, fy, lane, ring)}
       returns HxWx4 float32 image (row 0 = bottom)."""
    g = _build(shape['radii'], shape['amin'], shape['amax'],
               shape['lanes'], shape['lane_of_person'])
    img = g['base'].copy()
    rgb = img.reshape(-1, 4)[:, :3]          # flat view for fast indexing

    # highlight where each person is standing
    for i, p in people.items():
        if p['present'] and p['ring'] > 0 and p['lane'] in g['lane_idx']:
            c = np.array(COLOURS[i], np.float32)
            rgb[g['lane_idx'][p['lane']]] += c * 0.12            # whole lane
            rgb[g['cell_idx'][(p['lane'], p['ring'])]] += c * 0.35  # the cell

    # victory: inner ring glows gold
    if victory:
        pulse = 0.55 + 0.25 * math.sin(t * 6.0)
        ri = g['ring1_idx']
        rgb[ri] = rgb[ri] * (1 - pulse) + np.array(GOLD, np.float32) * pulse

    # web lines (only line pixels are touched)
    lc = np.array(GOLD if victory else (0.9, 0.9, 0.9), np.float32)
    li, la = g['line_idx'], g['line_a']
    rgb[li] = rgb[li] * (1 - la) + lc * la

    # people dots (only a small box around each dot)
    R = DOT_PX + 5
    for i, p in people.items():
        if not p['present']:
            continue
        px = g['ox'] + p['fx'] * g['scale']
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
        box[:] = box * (1 - fill) + np.array(COLOURS[i], np.float32) * fill

    np.minimum(img, 1.0, out=img)
    return img


def _ch(chop, name, default=0.0):
    c = chop[name] if chop is not None else None
    return c.eval() if c is not None else default


def onCook(scriptOp):
    logic = mod(LOGIC)
    shape = dict(radii=logic.RING_RADII, amin=logic.ANGLE_MIN, amax=logic.ANGLE_MAX,
                 lanes=logic.LANES, lane_of_person=logic.LANE_OF_PERSON)
    pos = op(POS_CHOP)
    cam = op(CAM_CHOP)
    people = {}
    for i in range(1, 5):
        people[i] = dict(present=_ch(cam, 'p%dpresent' % i) > 0.5,
                         fx=_ch(pos, 'p%dfx' % i), fy=_ch(pos, 'p%dfy' % i),
                         lane=int(_ch(pos, 'p%dlane' % i)),
                         ring=int(_ch(pos, 'p%dring' % i)))
    victory = _ch(pos, 'victory') > 0.5
    scriptOp.copyNumpyArray(render(shape, people, victory, absTime.seconds))
    return