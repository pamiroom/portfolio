"""
Green endpaper (見返し) for the inside of the journal's front board (design D).

Source: "Paper 006" from ambientCG (https://ambientcg.com/a/Paper006), an
unbleached paper with visible fibres and flecks, captured from a photo and made
tileable. License: CC0 1.0 Universal (https://ambientcg.com/license): free to
copy, modify and use commercially, no attribution required (credited in the
README anyway). We use only its colour map, re-dyed here to Pami's green, like
a sheet of dyed mould-made paper (色画用紙).

    python3 tools/textures/endpaper.py   # needs numpy, Pillow, cwebp (libwebp)

What it does
  - downloads the 2K colour map (checked against a SHA-256) into a temp dir
  - flattens slow light fall-off (no lighting direction left in it)
  - keeps the paper's own fibres, flecks and cloudiness (formation), softened,
    and dyes it #347324 on average; fibres that catch the light go paler, not
    brighter green: a matte, uncoated sheet
  - resizes to a seamless tile (wrap-around), shown at 1024 CSS px: fibres of
    a few px, as on a real A5 board seen whole
Output: src/assets/paper/endpaper-green.webp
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

URL = 'https://ambientcg.com/get?file=Paper006_2K-JPG.zip'
COLOR = 'Paper006_2K-JPG_Color.jpg'
COLOR_SHA256 = 'ed6a01da6e497e336faf11af28c3157d546e9bcec9c79ccf9fa9ee8c02a11b6e'
GREEN = np.array([52, 115, 36]) / 255.0  # --green #347324
CONTRAST = 2.4  # the paper's own light/dark, strengthened: dyed paper shows its fibres more than kraft
SIZE, QUALITY = 768, 74

dest = Path(__file__).resolve().parents[2] / 'src' / 'assets' / 'paper' / 'endpaper-green.webp'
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
    blur = np.exp(-2 * np.pi ** 2 * (f[:, None] ** 2 + f[None, :] ** 2) * 90 ** 2)
    lum = lum / np.real(np.fft.ifft2(np.fft.fft2(lum) * blur))

    # The darkest flecks (bark, dirt in the kraft) would read as specks of soot
    # on dyed paper: pull them halfway back towards the paper.
    lum = lum / lum.mean()
    lum = np.where(lum < 0.86, 0.86 - (0.86 - lum) * 0.5, lum)
    lum = 1 + (lum / lum.mean() - 1) * CONTRAST

    rgb = lum[..., None] * GREEN
    grey = rgb.mean(axis=2, keepdims=True)
    lit = np.clip((lum - 1) * 2.2, 0, 1)[..., None]
    rgb = rgb * (1 - 0.4 * lit) + (grey * 1.3 + 0.03) * 0.4 * lit
    rgb = rgb / rgb.reshape(-1, 3).mean(axis=0) * GREEN
    full = Image.fromarray(np.clip(rgb * 255, 0, 255).astype(np.uint8))

    # Wrap-around resize: resize a 3x3 tiling and keep the middle, so edges match.
    big = Image.new('RGB', (n * 3, n * 3))
    for i in range(3):
        for k in range(3):
            big.paste(full, (i * n, k * n))
    tile = big.resize((SIZE * 3, SIZE * 3), Image.Resampling.LANCZOS).crop((SIZE, SIZE, SIZE * 2, SIZE * 2))
    tile.save(tmp / 'tile.png')
    subprocess.run(['cwebp', '-quiet', '-q', str(QUALITY), '-m', '6', '-sharp_yuv', str(tmp / 'tile.png'), '-o', str(dest)], check=True)
    print(dest.name, SIZE, dest.stat().st_size, 'bytes, mean rgb', np.asarray(tile).reshape(-1, 3).mean(axis=0).round(1))
