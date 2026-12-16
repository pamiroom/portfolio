"""
Cotton sewing thread, as a small transparent texture (design D).

An original rendering, no source photo: a two-ply cotton thread lying on paper,
seen from above, rendered at 4x and tiled along its length. Drawn from a model
of the thing, not from a picture:
  - two plies twisted round each other (S twist), each a soft round bundle;
    the grooves between them slant across the thread
  - the fibres in each ply run along the ply's own spiral: fine light and dark
    streaks at that angle, uneven in strength
  - matte: broad, soft light from the upper left (no specular sheen), the far
    side in shade
  - dull mustard yellow; the dye a little uneven along the length
  - a few loose fibres standing off the edges
The thread is vertical in the tile; the tile repeats vertically.

    python3 tools/textures/thread.py   # needs numpy, Pillow, cwebp (libwebp)

Output: src/assets/binding/thread.webp  (shown 6 x 48 CSS px; the thread is
        3 px across in the middle of it)
"""

import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

S = 4                      # render scale (device px per CSS px)
W, L = 6 * S, 48 * S       # tile: 6 x 48 CSS px
R = 1.5 * S                # thread radius: 3 CSS px across
P = 6 * S                  # one full twist every 6 CSS px (two ply bands)
BASE = np.array([178, 146, 60]) / 255   # dull mustard
LIGHT = np.array([214, 188, 112]) / 255
DARK = np.array([92, 72, 24]) / 255

dest = Path(__file__).resolve().parents[2] / 'src' / 'assets' / 'binding' / 'thread.webp'
if not shutil.which('cwebp'):
    raise SystemExit('cwebp not found (brew install webp)')
rng = np.random.default_rng(11)

y, x = np.mgrid[0:L, 0:W].astype(float)
cx = (W - 1) / 2
u = (x - cx) / R                        # -1..1 across the thread
inside = np.clip(1 - np.abs(u), 0, 1)
body = np.sqrt(np.clip(1 - u ** 2, 0, 1))  # round section

# Ply: a coordinate that runs round the twist; grooves where it wraps.
t = (2 * y / P + 0.42 * u + 0.09 * np.sin(6 * np.pi * y / L + 0.7) + 0.05 * np.sin(10 * np.pi * y / L)) % 1.0  # twist not quite even
bulge = np.sin(np.pi * t) ** 0.55           # each ply a soft round bundle
groove = np.exp(-((t - 0.0) ** 2) / 0.004) + np.exp(-((t - 1.0) ** 2) / 0.004)

# Fibres along each ply's spiral: 1-D noise across the fibre direction,
# periodic in y so the tile repeats.
def streaks(scale, slant, amp):
    n = rng.normal(size=L)
    k = np.fft.rfftfreq(L)
    n = np.fft.irfft(np.fft.rfft(n) * np.exp(-(k * L / scale) ** 2), L)
    n = n / np.abs(n).max()
    idx = (np.round(y - slant * (x - cx))).astype(int) % L
    return n[idx] * amp

fibre = streaks(L / 1.5, -1.3, 1.0) + streaks(L / 4, -1.1, 0.5)
# the dye: slow unevenness along the length (periodic)
dye = 0.06 * np.sin(2 * np.pi * y / L + 1.3) + 0.04 * np.sin(4 * np.pi * y / L + 0.4)

# Light from the upper left, broad and matte.
light = 0.55 + 0.45 * body * (0.75 - 0.35 * u)
shade = light * (0.72 + 0.28 * bulge) - 0.22 * groove + 0.09 * fibre + dye
shade = np.clip(shade, 0, 1.15)

col = np.where(shade[..., None] < 0.62,
               DARK + (BASE - DARK) * (shade[..., None] / 0.62),
               BASE + (LIGHT - BASE) * np.clip((shade[..., None] - 0.62) / 0.5, 0, 1))
alpha = np.clip((1 - np.abs(u)) * R / 1.1, 0, 1)   # ~1 device px soft edge

img = np.dstack([np.clip(col * 255, 0, 255), alpha * 255]).astype(np.uint8)
im = Image.fromarray(img, 'RGBA')

# Loose fibres: thin, pale, short, curling off the edges.
fuzz = Image.new('RGBA', (W, L * 3), (0, 0, 0, 0))  # drawn in the middle third, then wrapped
d = ImageDraw.Draw(fuzz)
for _ in range(9):
    side = rng.choice([-1, 1])
    y0 = rng.uniform(0, L)
    x0 = cx + side * (R - 0.6 * S)
    pts = [(x0, y0)]
    ang = rng.uniform(0.35, 1.1) * side
    for _s in range(4):
        x0 += np.sin(ang) * rng.uniform(0.35, 0.7) * S
        y0 += np.cos(ang) * rng.uniform(0.2, 0.9) * S * rng.choice([-1, 1])
        ang += rng.normal(0, 0.35)
        pts.append((x0, y0))
    d.line([(px, py + L) for px, py in pts], fill=(214, 194, 128, int(rng.uniform(70, 120))), width=1)
fuzz = fuzz.filter(ImageFilter.GaussianBlur(0.4))
f3 = np.asarray(fuzz).astype(float)
fz = np.minimum(f3[:L] + f3[L:2 * L] + f3[2 * L:], 255)
base = np.asarray(im).astype(float)
a1 = base[..., 3:] / 255
a2 = np.clip(fz[..., 3:] / 255, 0, 1) * (1 - a1)
out_a = a1 + a2
rgb = (base[..., :3] * a1 + fz[..., :3] * a2) / np.maximum(out_a, 1e-6)
final = np.dstack([rgb, out_a * 255]).clip(0, 255).astype(np.uint8)

with tempfile.TemporaryDirectory() as tmp:
    png = Path(tmp) / 'thread.png'
    Image.fromarray(final, 'RGBA').save(png)
    subprocess.run(['cwebp', '-quiet', '-q', '82', '-alpha_q', '90', '-m', '6', '-exact', str(png), '-o', str(dest)], check=True)
print(dest.name, f'{W}x{L}', dest.stat().st_size, 'bytes')
