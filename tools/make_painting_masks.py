"""
sonificARTE - masks for the person-by-person painting reveal
============================================================

Each of the four dancers that the visitors play has a soft mask: white where the
dancer is (in the pale 1909 version and in the vivid 1910 version, so the region
covers both poses), black elsewhere. In TouchDesigner, `painting` (a GLSL TOP made
by td/scripts/setup_painting.py) shows

    weight = max(victory, mask1 * s0, mask2 * s1, mask3 * s2, mask4 * s3)
    colour = pale * (1 - weight) + vivid * weight

so a dancer turns vivid as their visitor walks towards the inner ring, and the rest
of the painting (the fifth dancer at the front, the sky and the hill) turns vivid
only at VICTORY.

The masks are plain greyscale PNGs in td/images/masks/: Aiko (or anyone) can repaint
them in any image editor, at 1280x720, white = this dancer. To make them again:

    .venv/bin/python tools/make_painting_masks.py

and, to see the reveal in steps (pale, person 1, persons 1-2, ..., victory):

    .venv/bin/python tools/make_painting_masks.py --preview preview.jpg
"""

import argparse
import os

import cv2
import numpy as np

WIDTH, HEIGHT = 1280, 720
FEATHER_PX = 45

# Polygons in 1280x720 pixels of td/images/dance_*.jpg (painting at x 100..1180).
# Person numbers as in the team's guide: 1 left, 2 centre-left, 3 centre-right, 4 right.
# Each polygon covers the dancer in both versions of the painting.
MASK_POLYGONS = {
    1: [(100, 0), (300, 0), (390, 120), (440, 250), (525, 300), (520, 370),
        (430, 380), (360, 470), (390, 610), (420, 720), (100, 720)],
    2: [(320, 0), (710, 0), (720, 120), (660, 250), (620, 360), (560, 400),
        (540, 520), (470, 520), (430, 400), (400, 250), (420, 160), (330, 60)],
    3: [(700, 0), (1140, 0), (1150, 220), (1060, 260), (990, 330), (960, 450),
        (790, 450), (720, 400), (740, 300), (780, 200), (700, 110)],
    4: [(1060, 190), (1180, 200), (1180, 720), (1080, 720), (1030, 560),
        (930, 520), (850, 510), (870, 440), (980, 380), (1040, 300)],
}


def render_mask(polygon, width=WIDTH, height=HEIGHT, feather=FEATHER_PX):
    """A float32 mask in 0..1: the filled polygon with a soft (Gaussian) edge."""
    mask = np.zeros((height, width), np.float32)
    cv2.fillPoly(mask, [np.array(polygon, np.int32)], 1.0)
    if feather > 0:
        k = int(feather) * 2 + 1
        mask = cv2.GaussianBlur(mask, (k, k), feather / 2.0)
    return np.clip(mask, 0.0, 1.0)


def reveal_weight(masks, levels, victory):
    """How vivid each pixel is, 0..1: the same formula as the GLSL shader.

    masks: list of 4 float masks (HxW, 0..1); levels: s0..s3 (0..1); victory: 0..1.
    """
    w = np.full(masks[0].shape, float(np.clip(victory, 0.0, 1.0)), np.float32)
    for mask, level in zip(masks, levels):
        w = np.maximum(w, mask * float(np.clip(level, 0.0, 1.0)))
    return w


def blend(pale, vivid, weight):
    """pale * (1 - weight) + vivid * weight, for HxWx3 uint8 images."""
    w = weight[..., None]
    out = pale.astype(np.float32) * (1.0 - w) + vivid.astype(np.float32) * w
    return np.clip(out + 0.5, 0, 255).astype(np.uint8)


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    images = os.path.join(here, '..', 'td', 'images')
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[1])
    parser.add_argument('--out', default=os.path.join(images, 'masks'))
    parser.add_argument('--preview', help='also write a contact sheet of the reveal steps')
    args = parser.parse_args()

    os.makedirs(args.out, exist_ok=True)
    masks = []
    for person, polygon in sorted(MASK_POLYGONS.items()):
        mask = render_mask(polygon)
        masks.append(mask)
        path = os.path.join(args.out, 'mask_person%d.png' % person)
        cv2.imwrite(path, (mask * 255 + 0.5).astype(np.uint8))
        print('wrote', path)

    if args.preview:
        pale = cv2.imread(os.path.join(images, 'dance_pale.jpg'))
        vivid = cv2.imread(os.path.join(images, 'dance_vivid.jpg'))
        steps = [('nobody', [0, 0, 0, 0], 0), ('person 1 inner', [1, 0, 0, 0], 0),
                 ('1 inner, 3 middle', [1, 0, 0.78, 0], 0), ('1-4 inner', [1, 1, 1, 1], 0.4),
                 ('VICTORY', [1, 1, 1, 1], 1)]
        tiles = []
        for label, levels, victory in steps:
            tile = blend(pale, vivid, reveal_weight(masks, levels, victory))
            tile = cv2.resize(tile, (640, 360), interpolation=cv2.INTER_AREA)
            cv2.putText(tile, label, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2)
            tiles.append(tile)
        tiles.append(np.zeros_like(tiles[0]))
        sheet = np.vstack([np.hstack(tiles[i:i + 2]) for i in range(0, len(tiles), 2)])
        cv2.imwrite(args.preview, sheet)
        print('wrote', args.preview)


if __name__ == '__main__':
    main()
