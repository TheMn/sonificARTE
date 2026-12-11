"""
sonificARTE - masks for the person-by-person painting reveal
============================================================

Each of the four dancers that the visitors play has a soft mask: white where the
dancer is (in the pale 1909 version and in the vivid 1910 version, so the region
covers both poses), black elsewhere. In TouchDesigner, `painting` (a GLSL TOP made
by td/scripts/setup_show.py) shows

    weight = max(victory, mask1 * s0, mask2 * s1, mask3 * s2, mask4 * s3)
    colour = pale * (1 - weight) + vivid * weight

so a dancer turns vivid as their visitor walks towards the inner ring, and the rest
of the painting (the fifth dancer at the front, the sky and the hill) turns vivid
only at VICTORY.

The masks are plain greyscale PNGs in td/images/masks/: Aiko (or anyone) can repaint
them in any image editor, at 1280x720, white = this dancer. TouchDesigner reads them
packed into one image, td/images/masks/masks.png (each at half size, person 1 top-left,
2 top-right, 3 bottom-left, 4 bottom-right), because the GLSL TOP takes only 3 inputs
on some builds. To make them all again from the polygons below:

    .venv/bin/python tools/make_painting_masks.py

or, after repainting mask_person*.png by hand, only repack them:

    .venv/bin/python tools/make_painting_masks.py --pack-only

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


def pack_atlas(masks):
    """The four masks at half size in one 1280x720 greyscale image, for TouchDesigner:
    person 1 top-left, 2 top-right, 3 bottom-left, 4 bottom-right (as the file is seen).
    One image keeps the GLSL TOP at 3 inputs (some builds offer no more)."""
    h, w = masks[0].shape
    small = [cv2.resize(m, (w // 2, h // 2), interpolation=cv2.INTER_AREA) for m in masks]
    return np.vstack([np.hstack(small[:2]), np.hstack(small[2:])])


def unpack_atlas(atlas, width=WIDTH, height=HEIGHT):
    """The four masks back at full size: what the shader samples."""
    h, w = atlas.shape[0] // 2, atlas.shape[1] // 2
    quads = [atlas[:h, :w], atlas[:h, w:], atlas[h:, :w], atlas[h:, w:]]
    return [cv2.resize(q, (width, height), interpolation=cv2.INTER_LINEAR) for q in quads]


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
    parser.add_argument('--pack-only', action='store_true',
                        help='only rebuild masks.png from the (repainted) mask_person*.png')
    args = parser.parse_args()

    os.makedirs(args.out, exist_ok=True)
    masks = []
    for person, polygon in sorted(MASK_POLYGONS.items()):
        path = os.path.join(args.out, 'mask_person%d.png' % person)
        if args.pack_only:
            mask = cv2.imread(path, cv2.IMREAD_GRAYSCALE).astype(np.float32) / 255.0
        else:
            mask = render_mask(polygon)
            cv2.imwrite(path, (mask * 255 + 0.5).astype(np.uint8))
            print('wrote', path)
        masks.append(mask)
    atlas_path = os.path.join(args.out, 'masks.png')
    cv2.imwrite(atlas_path, (pack_atlas(masks) * 255 + 0.5).astype(np.uint8))
    print('wrote', atlas_path)
    masks = unpack_atlas(cv2.imread(atlas_path, cv2.IMREAD_GRAYSCALE).astype(np.float32) / 255.0)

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
