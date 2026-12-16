"""
Book cloth for the journal cover: an original, procedurally woven texture.

Not a photo and not a third-party asset: every thread is computed here, so the
texture is ours to use. The tile is seamless by construction (all noise is
periodic, every thread count divides the tile), so it repeats without a seam.

    python3 tools/textures/cloth.py   # needs numpy, Pillow and cwebp (libwebp)

What it models (a plain-weave cotton/linen book cloth, matte):
  - warp (vertical) and weft (horizontal) threads, over-under, with crimp
  - each thread a little uneven: wobble, slubs (thick and thin runs), its own dye lot
  - twist: faint diagonal plies along each thread
  - loose fibres lying on the surface, a few lighter (rubbed) ones
  - a soft matte light from the upper left; no specular highlight, highlights pale
    rather than more saturated
Output
  - src/assets/cloth/cloth-green.webp: the cloth, averaged to Pami's green (#347324)
"""

import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

N = 768            # tile, raster px (shown at 384 CSS px: 2x for retina)
P = 6              # thread pitch, raster px -> 128 threads each way
SEED = 7
TARGET = np.array([52, 115, 36], dtype=np.float64)  # --green #347324

rng = np.random.default_rng(SEED)
y, x = np.mgrid[0:N, 0:N].astype(np.float64)


def smooth_noise(sx: float, sy: float, amp: float = 1.0) -> np.ndarray:
    """Periodic gaussian-filtered noise (circular, so it tiles), unit std * amp."""
    white = rng.standard_normal((N, N))
    fy = np.fft.fftfreq(N)[:, None]
    fx = np.fft.fftfreq(N)[None, :]
    kernel = np.exp(-2 * (np.pi ** 2) * ((fx * sx) ** 2 + (fy * sy) ** 2))
    out = np.real(np.fft.ifft2(np.fft.fft2(white) * kernel))
    out /= out.std() + 1e-9
    return out * amp


# ── thread geometry ─────────────────────────────────────────────
# Wobble: a thread drifts sideways slowly along its length.
xw = x + smooth_noise(2.5, 34, 0.85)       # warp centre lines
yv = y + smooth_noise(34, 2.5, 0.85)       # weft centre lines
iw = np.floor(xw / P).astype(int)
jv = np.floor(yv / P).astype(int)
uw = xw / P - iw                            # 0..1 across a warp thread
uv = yv / P - jv                            # 0..1 across a weft thread

# Slubs: thick and thin runs along each thread.
slub_w = smooth_noise(1.2, 18, 1.0)
thick_w = np.clip(0.9 + 0.08 * slub_w, 0.7, 1.0)
slub_v = smooth_noise(18, 1.2, 1.0)
thick_v = np.clip(0.9 + 0.08 * slub_v, 0.7, 1.0)

dw = np.abs(uw - 0.5) * 2 / thick_w        # 0 centre .. 1 edge
dv = np.abs(uv - 0.5) * 2 / thick_v
cross_w = np.sqrt(np.clip(1 - dw ** 2, 0, 1))
cross_v = np.sqrt(np.clip(1 - dv ** 2, 0, 1))

# Crimp: a thread arches over the crossing thread and dips under the next.
along_w = (y / P) % 1.0
along_v = (x / P) % 1.0
crimp_w = 0.6 + 0.4 * np.sin(np.pi * along_w) ** 0.6
crimp_v = 0.6 + 0.4 * np.sin(np.pi * along_v) ** 0.6

warp_top = ((iw + jv) % 2) == 0

h_w = cross_w * crimp_w
h_v = cross_v * crimp_v
H = np.where(warp_top, np.maximum(h_w, 0.55 * h_v), np.maximum(h_v, 0.55 * h_w))
is_warp = np.where(warp_top, h_w >= 0.55 * h_v, h_w * 1.0 > h_v)
H = H + smooth_noise(0.8, 0.8, 0.02)       # nothing is perfectly round

# ── light (matte, from the upper left) ──────────────────────────
gy, gx = np.gradient(H * 2.4)
nz = np.ones_like(H)
norm = np.sqrt(gx ** 2 + gy ** 2 + nz ** 2)
L = np.array([-0.55, -0.65, 1.0])
L /= np.linalg.norm(L)
lambert = (-gx * L[0] - gy * L[1] + nz * L[2]) / norm
occl = 0.76 + 0.24 * np.clip(H, 0, 1) ** 0.7    # gaps between threads sit in shade
shade = (0.74 + 0.26 * lambert) * occl

# ── fibre and twist ─────────────────────────────────────────────
fib_w = smooth_noise(0.45, 3.2, 1.0)        # streaks along the warp
fib_v = smooth_noise(3.2, 0.45, 1.0)        # streaks along the weft
fibre = np.where(is_warp, fib_w, fib_v)
twist_w = np.cos(2 * np.pi * (y / (P * 0.9) + uw * 0.9))
twist_v = np.cos(2 * np.pi * (x / (P * 0.9) + uv * 0.9))
twist = np.where(is_warp, twist_w, twist_v)
tex = 1 + 0.055 * fibre + 0.03 * twist

# Each thread from a slightly different dye lot (heathered, not flat).
lot_w = rng.normal(0, 0.03, 128 + 2)[np.clip(iw % 128, 0, 129)]
lot_v = rng.normal(0, 0.03, 128 + 2)[np.clip(jv % 128, 0, 129)]
lot = np.where(is_warp, lot_w, lot_v)

# A faint, large unevenness of dye inside the tile (the rest comes from CSS,
# with a different period so the repeat never lines up).
mottle = smooth_noise(90, 90, 0.025)

slub = np.where(is_warp, slub_w, slub_v)
lum = shade * tex * (1 + lot) * (1 + mottle) * (1 + 0.035 * slub)

# Warp a touch warmer, weft a touch cooler: how dyed cotton cloth reads up close.
warm = np.array([1.035, 1.0, 0.94])
cool = np.array([0.965, 1.0, 1.05])
tint = np.where(is_warp[..., None], warm, cool)

rgb = lum[..., None] * tint

# ── loose fibres on the surface ─────────────────────────────────
fuzz = np.zeros((N, N))
for k in range(420):
    cx, cy = rng.uniform(0, N, 2)
    ang = rng.uniform(0, np.pi)
    length = rng.uniform(6, 26)
    bend = rng.normal(0, 0.05)
    strength = rng.uniform(0.2, 0.7) * (1.0 if k % 9 else 1.4)  # a few rubbed, lighter ones
    for t in np.linspace(-length / 2, length / 2, int(length * 2)):
        a = ang + bend * t
        px = int(round(cx + np.cos(a) * t)) % N
        py = int(round(cy + np.sin(a) * t)) % N
        fuzz[py, px] = max(fuzz[py, px], strength)
# soften to sub-pixel hairs
fy = np.fft.fftfreq(N)[:, None]
fx = np.fft.fftfreq(N)[None, :]
fuzz = np.real(np.fft.ifft2(np.fft.fft2(fuzz) * np.exp(-2 * np.pi ** 2 * (fx ** 2 + fy ** 2) * 0.35)))
fuzz = np.clip(fuzz, 0, 1)
# loose fibres read pale and greyish, not as brighter green
pale = rgb.mean(axis=2, keepdims=True) * 1.45 + 0.03
rgb = rgb * (1 - 0.45 * fuzz[..., None]) + pale * 0.45 * fuzz[..., None]

# Matte: dyed cotton does not get more saturated where it catches light, it
# gets paler. Pull every pixel part-way to its own grey.
grey = rgb.mean(axis=2, keepdims=True)
rgb = grey + (rgb - grey) * 0.8

# ── colour: average exactly to the brand green ──────────────────
mean = rgb.reshape(-1, 3).mean(axis=0)
out = rgb / mean * (TARGET / 255.0)
out = np.clip(out * 255, 0, 255).astype(np.uint8)

dest = Path(__file__).resolve().parents[2] / 'src' / 'assets' / 'cloth'
dest.mkdir(parents=True, exist_ok=True)
if not shutil.which('cwebp'):
    raise SystemExit('cwebp not found (brew install webp)')
with tempfile.TemporaryDirectory() as tmp:
    png = Path(tmp) / 'cloth-green.png'
    Image.fromarray(out, 'RGB').save(png)
    subprocess.run(['cwebp', '-quiet', '-q', '80', '-m', '6', str(png), '-o', str(dest / 'cloth-green.webp')], check=True)

print('mean rgb', out.reshape(-1, 3).mean(axis=0).round(1), '->', dest)
