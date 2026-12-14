#!/usr/bin/env python3
"""Create 1200x630 share-preview images (assets/og/<slug>.jpg) from assets/img/<slug>.jpg.

- Landscape photos at least ~1.45:1: crop to 1200x630 around the busiest (most detailed) band,
  preferring the centre, then scale (Lanczos) and lightly sharpen.
- Portrait, square or small photos: the whole photo is fitted inside 1200x630 (never distorted)
  over a blurred, slightly darkened cover-scaled copy of itself.
No text is added. Run: python3 scripts/make_og.py
"""
import glob, os
from PIL import Image, ImageFilter, ImageEnhance, ImageStat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1200, 630
TARGET = W / H
MIN_RATIO = 1.45


def detail_band(im, axis, win, length):
    g = im.convert("L")
    best, best_score = (length - win) // 2, -1
    steps = 24
    for k in range(steps + 1):
        off = round((length - win) * k / steps)
        box = (0, off, im.width, off + win) if axis == "y" else (off, 0, off + win, im.height)
        edges = g.crop(box).filter(ImageFilter.FIND_EDGES)
        edges = edges.crop((2, 2, edges.width - 2, edges.height - 2))
        score = ImageStat.Stat(edges).mean[0]
        score *= 1.0 - 0.12 * abs(k / steps - 0.5) * 2
        if score > best_score:
            best, best_score = off, score
    return best


def cover(im, w, h):
    s = max(w / im.width, h / im.height)
    r = im.resize((max(w, round(im.width * s)), max(h, round(im.height * s))), Image.LANCZOS)
    l, t = (r.width - w) // 2, (r.height - h) // 2
    return r.crop((l, t, l + w, t + h))


def make(src, dst):
    im = Image.open(src).convert("RGB")
    ratio = im.width / im.height
    if ratio >= MIN_RATIO:
        if ratio > TARGET:
            win = round(im.height * TARGET)
            off = detail_band(im, "x", win, im.width)
            im = im.crop((off, 0, off + win, im.height))
        else:
            win = round(im.width / TARGET)
            off = detail_band(im, "y", win, im.height)
            im = im.crop((0, off, im.width, off + win))
        out = im.resize((W, H), Image.LANCZOS)
        out = out.filter(ImageFilter.UnsharpMask(radius=1.2, percent=60, threshold=2))
        mode = "crop"
    else:
        bg = cover(im, W, H).filter(ImageFilter.GaussianBlur(30))
        bg = ImageEnhance.Brightness(bg).enhance(0.82)
        bg = ImageEnhance.Color(bg).enhance(0.9)
        s = H / im.height
        if im.width * s > W * 0.9:
            s = W * 0.9 / im.width
        fw, fh = round(im.width * s), round(im.height * s)
        fg = im.resize((fw, fh), Image.LANCZOS)
        if s > 1.05:
            fg = fg.filter(ImageFilter.UnsharpMask(radius=1.2, percent=50, threshold=2))
        x, y = (W - fw) // 2, (H - fh) // 2
        shadow = Image.new("L", (W, H), 0)
        shadow.paste(110, (x - 6, y - 6, x + fw + 6, y + fh + 6))
        shadow = shadow.filter(ImageFilter.GaussianBlur(14))
        bg = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), bg, shadow)
        bg.paste(fg, (x, y))
        out, mode = bg, "fit+blur"
    out.save(dst, "JPEG", quality=85, optimize=True, progressive=True)
    return mode


if __name__ == "__main__":
    os.makedirs(os.path.join(ROOT, "assets", "og"), exist_ok=True)
    for src in sorted(glob.glob(os.path.join(ROOT, "assets", "img", "*.jpg"))):
        slug = os.path.splitext(os.path.basename(src))[0]
        mode = make(src, os.path.join(ROOT, "assets", "og", slug + ".jpg"))
        print(slug.ljust(45), mode)
