"""一次性修复桌宠立绘：
1) 素材背景是「透明网格」被拍成了实体灰白格子（alpha=255）——
   只抠「低饱和浅灰」且从画布边缘连通的区域；暖色皮肤 / 粉色头发绝不会进候选。
2) 全身立绘裁成半身像，居中放进正方形透明画布。

用法：.venv/bin/python scripts/tools/fix_desk_pet_sprites.py
原图备份在 frontend/static/desk_pet/_originals/，重复运行幂等。
"""
from __future__ import annotations

import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

ASSET_DIR = Path(__file__).resolve().parents[2] / "frontend" / "static" / "desk_pet"
BACKUP_DIR = ASSET_DIR / "_originals"
TARGET_SIZE = 480
PAD_RATIO = 0.04
BUST_RATIO = 0.62
# 棋盘格：近灰 + 偏亮。皮肤是暖色（R 明显高于 B），不会进这里。
CHROMA_MAX = 18
LIGHT_MIN = 185
# 保护暖肤 / 粉发：只要偏暖就不抠
WARM_DELTA = 18  # R - B
# 轻微膨胀只桥接棋盘格抗锯齿缝，绝不能大到连进脸
DILATE_PX = 2


def _bg_mask(rgb: np.ndarray) -> np.ndarray:
    r = rgb[..., 0].astype(np.int16)
    g = rgb[..., 1].astype(np.int16)
    b = rgb[..., 2].astype(np.int16)
    maxc = np.maximum(np.maximum(r, g), b)
    minc = np.minimum(np.minimum(r, g), b)
    chroma = maxc - minc
    warm = (r - b) >= WARM_DELTA
    # 粉色头发：R 高且相对绿也偏高
    pinkish = (r >= 180) & ((r - g) >= 20)
    grayish = chroma <= CHROMA_MAX
    light = minc >= LIGHT_MIN
    return grayish & light & ~warm & ~pinkish


def _strip_checkerboard(arr: np.ndarray) -> np.ndarray:
    bgmask = _bg_mask(arr[..., :3])
    if DILATE_PX > 0:
        dilated = ndimage.binary_dilation(
            bgmask, structure=np.ones((DILATE_PX * 2 + 1, DILATE_PX * 2 + 1))
        )
    else:
        dilated = bgmask
    labeled, _ = ndimage.label(dilated, structure=np.ones((3, 3)))
    border_labels = set(labeled[0, :].tolist()) | set(labeled[-1, :].tolist())
    border_labels |= set(labeled[:, 0].tolist()) | set(labeled[:, -1].tolist())
    border_labels.discard(0)
    border_mask = np.isin(labeled, list(border_labels))
    # 只删「原本就是灰白候选」的像素，不删膨胀桥接带上的角色像素
    remove_mask = bgmask & border_mask
    alpha = arr[..., 3].copy()
    alpha[remove_mask] = 0
    # 边缘轻微羽化，去掉锯齿灰边
    alpha = np.array(Image.fromarray(alpha, mode="L").filter(ImageFilter.GaussianBlur(0.8)))
    out = arr.copy()
    out[..., 3] = alpha
    return out


def _bbox(alpha: np.ndarray, threshold: int = 12):
    ys, xs = np.where(alpha > threshold)
    if len(xs) == 0:
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


def _process(path: Path) -> bool:
    im = Image.open(path).convert("RGBA")
    arr = _strip_checkerboard(np.array(im))

    box = _bbox(arr[..., 3])
    if not box:
        return False
    x0, y0, x1, y1 = box
    full_h = y1 - y0
    bust_y1 = min(y1, y0 + int(full_h * BUST_RATIO))
    bust = Image.fromarray(arr).crop((x0, y0, x1 + 1, bust_y1 + 1))

    bust_arr = np.array(bust)
    tight = _bbox(bust_arr[..., 3])
    if tight:
        tx0, ty0, tx1, ty1 = tight
        bust = bust.crop((tx0, ty0, tx1 + 1, ty1 + 1))

    cw, ch = bust.size
    max_content = int(TARGET_SIZE * (1 - PAD_RATIO * 2))
    scale = min(max_content / cw, max_content / ch)
    new_w, new_h = max(1, round(cw * scale)), max(1, round(ch * scale))
    resized = bust.resize((new_w, new_h), Image.LANCZOS)

    canvas = Image.new("RGBA", (TARGET_SIZE, TARGET_SIZE), (0, 0, 0, 0))
    ox = (TARGET_SIZE - new_w) // 2
    oy = (TARGET_SIZE - new_h) // 2
    canvas.paste(resized, (ox, oy), resized)
    canvas.save(path, optimize=True)
    return True


def main() -> None:
    BACKUP_DIR.mkdir(exist_ok=True)
    targets = sorted(p for p in ASSET_DIR.glob("*.png") if p.parent == ASSET_DIR)
    if not targets:
        print("没有找到待处理的 PNG。")
        return
    for path in targets:
        backup = BACKUP_DIR / path.name
        if not backup.exists():
            shutil.copy2(path, backup)
        shutil.copy2(backup, path)
        ok = _process(path)
        print(("OK  " if ok else "SKIP"), path.name)


if __name__ == "__main__":
    main()
