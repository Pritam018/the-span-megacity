"""Finishing pass: bloom, sun shafts, filmic grade, vignette, grain and fades.
python3 post/grade.py <frames_dir> <out_dir>"""
import glob
import json
import os
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from scene.timing import TOTAL

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


def to_img(a, size=None):
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
    return im.resize(size, Image.BILINEAR) if size else im


def to_arr(im, size=None):
    if size:
        im = im.resize(size, Image.BILINEAR)
    return np.asarray(im, np.float32) / 255


def screen(a, b):
    return 1 - (1 - a) * (1 - np.clip(b, 0, 1))


def bloom(img, lum):
    h, w = lum.shape
    bright = img * np.clip((lum - 0.74) / 0.26, 0, 1)[..., None]
    small = to_img(bright, (w // 4, h // 4))
    near = to_arr(small.filter(ImageFilter.GaussianBlur(w / 900)), (w, h))
    wide = to_arr(small.filter(ImageFilter.GaussianBlur(w / 140)), (w, h))
    return screen(img, near * 0.35 + wide * 0.45)


def shafts(img, lum, sx, sy):
    """Screen-space god rays: smear what is bright around the sun away from it."""
    h, w = lum.shape
    size = (w // 4, h // 4)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d2 = (xx / w - sx) ** 2 + ((yy / h - sy) * h / w) ** 2
    mask = np.clip((lum - 0.68) / 0.3, 0, 1) * np.exp(-d2 / 0.035)
    src = to_img(img * mask[..., None], size)
    cx, cy = sx * size[0], sy * size[1]
    acc, total = 0, 0
    for k in range(32):
        s, weight = 1 - 0.017 * k, 0.95 ** k
        layer = src.transform(size, Image.AFFINE, (s, 0, cx * (1 - s), 0, s, cy * (1 - s)), Image.BILINEAR)
        acc = acc + to_arr(layer) * weight
        total += weight
    rays = to_arr(to_img(acc / total).filter(ImageFilter.GaussianBlur(1.2)), (w, h))
    return screen(img, rays * np.array([1.5, 1.05, 0.65], np.float32))


def grade(img, frame):
    h, w = img.shape[:2]
    img = img + 0.22 * (img * img * (3 - 2 * img) - img)
    lum = (img @ LUMA)[..., None]
    img = img + (1 - lum) ** 3 * np.array([-0.010, 0.004, 0.020], np.float32)
    img = img + lum ** 2 * np.array([0.030, 0.006, -0.028], np.float32)
    lum = (img @ LUMA)[..., None]
    img = lum + (img - lum) * 1.08
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r2 = ((xx / w - 0.5) ** 2 + (yy / h - 0.5) ** 2) * 2
    img = img * (1 - 0.22 * np.clip(r2 - 0.12, 0, 1))[..., None]
    grain = np.random.default_rng(frame).normal(0, 0.010, (h, w)).astype(np.float32)
    return img + grain[..., None] * (1 - 0.5 * lum)


def finish(job):
    path, out = job
    with open(path[:-4] + ".json") as f:
        meta = json.load(f)
    img = to_arr(Image.open(path).convert("RGB"))
    lum = img @ LUMA
    img = bloom(img, lum)
    if meta["sun_front"] and -0.2 < meta["sun_x"] < 1.2 and -0.2 < meta["sun_y"] < 1.2:
        img = shafts(img, lum, meta["sun_x"], meta["sun_y"])
    frame = meta["frame"]
    img = grade(img, frame) * max(0.0, min(1.0, (frame + 2) / 16, (TOTAL - frame) / 30))
    to_img(img).save(out, quality=97, subsampling=0)


def main():
    src, dst = sys.argv[1], sys.argv[2]
    os.makedirs(dst, exist_ok=True)
    frames = sorted(glob.glob(os.path.join(src, "f*.jpg")))
    jobs = [(p, os.path.join(dst, "%05d.jpg" % i)) for i, p in enumerate(frames) if os.path.exists(p[:-4] + ".json")]
    if not jobs:
        sys.exit("no rendered frames found")
    with Pool() as pool:
        pool.map(finish, jobs, chunksize=4)
    print("graded", len(jobs), "frames")


if __name__ == "__main__":
    main()
  
