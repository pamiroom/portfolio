"""
Book cloth for the journal cover, from a photographed linen weave.

Source: "Fabric 030" from ambientCG (https://ambientcg.com/a/Fabric030), a grey
plain-weave linen captured from a photo and made tileable. License: CC0 1.0
Universal (https://ambientcg.com/license): free to copy, modify and use
commercially, no attribution required (we credit it anyway, in the README).
We use only its colour map, re-dyed here to Pami's green.

    python3 tools/textures/bookcloth.py   # needs numpy, Pillow, cwebp (libwebp)

What it does
  - downloads the 2K colour map (checked against a SHA-256) into a temp dir
  - flattens any slow light fall-off in the photo (no directional lighting left)
  - takes the weave's light and dark (the photo's own threads, slubs and fibres)
    and dyes it Pami's green (#347324 on average); where a thread catches the
    light it goes paler, not brighter green, as matte cotton does
  - resizes to seamless tiles (wrap-around, so no seam), shown at 768 CSS px:
    about 2.5 px per thread, the scale of real book linen on an A5 notebook
    seen whole. Two files, picked by the browser with image-set():
Output: src/assets/cloth/bookcloth-green.webp     (896 px, high-density screens)
        src/assets/cloth/bookcloth-green-1x.webp  (768 px, 1x screens)
        src/assets/cloth/bookcloth-deep.webp      (768 px, design D: the deeper
            green #254B23 of the cloth round the endpaper; only a band of it
            shows, so a lighter encode)
"""

import hashlib
import shutil
import subprocess
import tempfile
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

URL = 'https://ambientcg.com/get?file=Fabric030_2K-JPG.zip'
COLOR = 'Fabric030_2K-JPG_Color.jpg'
COLOR_SHA256 = '7aa2ae8d953523c1e7489b4fa7ffd3cfda8f463738db4ddebbbaf126a1ee351a'
GREEN = np.array([52, 115, 36]) / 255.0  # --green #347324
CONTRAST = 1.0  # how much of the photo's light/dark is kept
DEEP = np.array([37, 75, 35]) / 255.0  # design D's cloth, #254B23
TILES = (
    ('bookcloth-green.webp', 896, 50, GREEN),
    ('bookcloth-green-1x.webp', 768, 55, GREEN),
    ('bookcloth-deep.webp', 768, 42, DEEP),
)

dest_dir = Path(__file__).resolve().parents[2] / 'src' / 'assets' / 'cloth'
if not shutil.which('cwebp'):
    raise SystemExit('cwebp not found (brew install webp)')

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    req = urllib.request.Request(URL, headers={'User-Agent': 'texture-build'})
    with urllib.request.urlopen(req, timeout=120) as res, open(tmp / 'src.zip', 'wb') as out:
        shutil.copyfileobj(res, out)
    with zipfile.ZipFile(tmp / 'src.zip') as archive:
        data = archive.read(COLOR)
    if hashlib.sha256(data).hexdigest() != COLOR_SHA256:
        raise SystemExit('source colour map changed upstream; check it before using')
    (tmp / COLOR).write_bytes(data)

    photo = np.asarray(Image.open(tmp / COLOR).convert('RGB'), dtype=np.float64) / 255.0
    lum = photo.mean(axis=2)
    n = lum.shape[0]

    # Flat-field: divide out the slow light fall-off (periodic blur, so it still tiles).
    f = np.fft.fftfreq(n)
    blur = np.exp(-2 * np.pi ** 2 * (f[:, None] ** 2 + f[None, :] ** 2) * 60 ** 2)
    lum = lum / np.real(np.fft.ifft2(np.fft.fft2(lum) * blur))

    lum = 1 + (lum / lum.mean() - 1) * CONTRAST

    def dyed(green):
        rgb = lum[..., None] * green
        grey = rgb.mean(axis=2, keepdims=True)
        lit = np.clip((lum - 1) * 1.5, 0, 1)[..., None]
        rgb = rgb * (1 - 0.35 * lit) + (grey * 1.25 + 0.02) * 0.35 * lit
        rgb = rgb / rgb.reshape(-1, 3).mean(axis=0) * green
        full = Image.fromarray(np.clip(rgb * 255, 0, 255).astype(np.uint8))
        # Wrap-around resize: resize a 3x3 tiling and keep the middle, so edges match.
        big = Image.new('RGB', (n * 3, n * 3))
        for i in range(3):
            for k in range(3):
                big.paste(full, (i * n, k * n))
        return big

    for name, size, quality, green in TILES:
        tile = dyed(green).resize((size * 3, size * 3), Image.Resampling.LANCZOS).crop((size, size, size * 2, size * 2))
        tile.save(tmp / 'tile.png')
        subprocess.run(['cwebp', '-quiet', '-q', str(quality), '-m', '6', '-sharp_yuv', str(tmp / 'tile.png'), '-o', str(dest_dir / name)], check=True)
        print(name, size, (dest_dir / name).stat().st_size, 'mean rgb', np.asarray(tile).reshape(-1, 3).mean(axis=0).round(1))
