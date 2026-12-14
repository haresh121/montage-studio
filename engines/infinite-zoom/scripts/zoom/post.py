"""Per-frame finishing for zoom videos: speed-based zoom blur, bloom, grain, vignette. All uint8 OpenCV ops."""
import cv2, numpy as np

_cache = {}

def _grain(h, w, seed=11):
    k = ("g", h, w)
    if k not in _cache:
        rng = np.random.default_rng(seed); g = rng.normal(0, 1, (h // 2, w // 2)).astype(np.float32)
        g = cv2.resize(cv2.GaussianBlur(g, (0, 0), 0.7), (w, h)); _cache[k] = np.clip(128 + g * 9, 0, 255).astype(np.uint8)
    return _cache[k]

def _vig(h, w, amt):
    k = ("v", h, w, amt)
    if k not in _cache:
        y, x = np.mgrid[0:h, 0:w].astype(np.float32); d = np.hypot((x - w / 2) / (w / 2), (y - h / 2) / (h / 2)) / 1.25
        _cache[k] = np.clip(255 * (1 - amt * d ** 2.2), 0, 255).astype(np.uint8)[..., None].repeat(3, 2)
    return _cache[k]

def zoom_blur(img, center, rate):
    """rate = zoom factor change per frame (e.g. 1.04). Blends 3 copies scaled about the zoom centre."""
    if rate < 1.004: return img
    acc = img.astype(np.uint16); n = 1
    for k in (0.33, 0.66):
        s = 1 + (rate - 1) * k * 1.6; M = cv2.getRotationMatrix2D(center, 0, s)
        acc += cv2.warpAffine(img, M, (img.shape[1], img.shape[0]), borderMode=cv2.BORDER_REFLECT); n += 1
    return (acc // n).astype(np.uint8)

def finish(img, look="painted", center=None, rate=1.0):
    h, w = img.shape[:2]
    if center is not None: img = zoom_blur(img, center, rate)
    if look in ("painted", "lowpoly"):  # bloom: bright parts glow (quarter-res blur)
        sm = cv2.resize(img, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
        br = cv2.subtract(sm, (200, 200, 200, 0)); br = cv2.GaussianBlur(br, (0, 0), 9)
        img = cv2.add(img, cv2.resize(cv2.multiply(br, (0.9, 0.9, 0.9, 0)), (w, h)))
    if look == "painted":
        g = _grain(h, w); img = cv2.addWeighted(img, 1.0, cv2.merge([g, g, g]), 0.07, -0.07 * 128)
    img = cv2.multiply(img, _vig(h, w, 0.35 if look != "flat" else 0.18), scale=1 / 255)
    return img
