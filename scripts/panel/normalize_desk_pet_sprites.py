#!/usr/bin/env python3
"""Normalize desk-pet PNGs so character bodies share the same on-canvas size.

Usage (repo root):
    .venv/bin/python scripts/panel/normalize_desk_pet_sprites.py

Reads originals from frontend/static/desk_pet/_raw_original/ when present,
otherwise snapshots current PNGs there first. Writes normalized files back
to frontend/static/desk_pet/*.png.
"""
from __future__ import annotations

from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SPRITE_DIR = ROOT / "frontend" / "static" / "desk_pet"
RAW_DIR = SPRITE_DIR / "_raw_original"

CANVAS = 480
TARGET = 432  # body max side after normalize
THR = 36
MIN_AREA = 400


def _components(mask: np.ndarray) -> list[tuple[int, int, int, int, int]]:
    h, w = mask.shape
    visited = np.zeros_like(mask, dtype=bool)
    out: list[tuple[int, int, int, int, int]] = []
    for y in range(h):
        for x in np.where(mask[y] & ~visited[y])[0]:
            if visited[y, x]:
                continue
            q = deque([(y, x)])
            visited[y, x] = True
            miny = maxy = y
            minx = maxx = x
            area = 0
            while q:
                cy, cx = q.popleft()
                area += 1
                miny = min(miny, cy)
                maxy = max(maxy, cy)
                minx = min(minx, cx)
                maxx = max(maxx, cx)
                for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                    if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not visited[ny, nx]:
                        visited[ny, nx] = True
                        q.append((ny, nx))
            out.append((area, minx, miny, maxx + 1, maxy + 1))
    return out


def _paste_clip(canvas: Image.Image, subject: Image.Image, x: int, y: int) -> None:
    cw, ch = canvas.size
    sw, sh = subject.size
    sx0, sy0 = max(0, -x), max(0, -y)
    dx0, dy0 = max(0, x), max(0, y)
    sx1, sy1 = min(sw, cw - x), min(sh, ch - y)
    if sx1 <= sx0 or sy1 <= sy0:
        return
    canvas.alpha_composite(subject.crop((sx0, sy0, sx1, sy1)), (dx0, dy0))


def normalize_one(src: Path, dest: Path) -> str:
    rgba = Image.open(src).convert("RGBA")
    alpha = np.array(rgba.split()[-1])
    m = alpha >= THR
    m2 = m.copy()
    m2[1:] |= m[:-1]
    m2[:-1] |= m[1:]
    m2[:, 1:] |= m[:, :-1]
    m2[:, :-1] |= m[:, 1:]
    allc = _components(m2)
    if not allc:
        rgba.save(dest)
        return f"{src.name}: empty"
    keep = [c for c in allc if c[0] >= MIN_AREA] or [max(allc, key=lambda c: c[0])]
    minx = min(c[1] for c in keep)
    miny = min(c[2] for c in keep)
    maxx = max(c[3] for c in keep)
    maxy = max(c[4] for c in keep)
    bw, bh = maxx - minx, maxy - miny
    scale = TARGET / max(bw, bh)

    pad = int(round(max(bw, bh) * 0.35))
    fx0, fy0 = max(0, minx - pad), max(0, miny - pad)
    fx1, fy1 = min(rgba.width, maxx + pad), min(rgba.height, maxy + pad)
    for _area, x0, y0, x1, y1 in allc:
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        if (minx - pad) <= cx <= (maxx + pad) and (miny - pad) <= cy <= (maxy + pad):
            fx0, fy0 = min(fx0, x0), min(fy0, y0)
            fx1, fy1 = max(fx1, x1), max(fy1, y1)

    subject = rgba.crop((fx0, fy0, fx1, fy1))
    body_cx = ((minx + maxx) / 2 - fx0) * scale
    body_cy = ((miny + maxy) / 2 - fy0) * scale
    nw = max(1, int(round(subject.width * scale)))
    nh = max(1, int(round(subject.height * scale)))
    subject = subject.resize((nw, nh), Image.Resampling.LANCZOS)
    x = int(round(CANVAS / 2 - body_cx))
    y = int(round(CANVAS / 2 - body_cy))
    canvas = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    _paste_clip(canvas, subject, x, y)
    canvas.save(dest, optimize=True)
    return f"{src.name}: body {bw}x{bh} -> scale {scale:.3f}"


def main() -> int:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    current = sorted(SPRITE_DIR.glob("*.png"))
    if not current:
        print(f"no sprites in {SPRITE_DIR}", flush=True)
        return 1
    # Snapshot originals once
    for p in current:
        bak = RAW_DIR / p.name
        if not bak.exists():
            Image.open(p).convert("RGBA").save(bak)
    sources = sorted(RAW_DIR.glob("*.png"))
    for src in sources:
        print(normalize_one(src, SPRITE_DIR / src.name))
    print("done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
