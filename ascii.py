"""Cut-out photo (PNG with transparency) -> ASCII for a dark card.
Bright pixels get dense chars; transparent background becomes spaces.
Usage: python ascii.py face.png 60 > face.txt"""
import sys
import cv2
import numpy as np
from PIL import Image

RAMP = " .,:;i1tfLCG08@"  # dim -> bright; these letters have even, steadily rising ink
BLANK = 0.25  # darkest 25% of tones become spaces
HAIR_TOP = 0.28  # top share of the image treated as hair
CONTRAST = 7  # steepness of the s-curve; higher = punchier, but eyes go empty
W = int(sys.argv[2]) if len(sys.argv) > 2 else 60

a = np.asarray(Image.open(sys.argv[1]).convert("RGBA"))
alpha, g = cv2.erode(a[..., 3], np.ones((7, 7), np.uint8)), cv2.cvtColor(a[..., :3], cv2.COLOR_RGB2GRAY)
hair = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8)).apply(g)  # strong local contrast: texture in dark hair
g = cv2.createCLAHE(clipLimit=1.5, tileGridSize=(4, 4)).apply(g)  # mild local contrast
g = cv2.addWeighted(g, 1.4, cv2.GaussianBlur(g, (0, 0), 2), -0.4, 0)  # light sharpen; more gives hollow eyes

h = int(g.shape[0] / g.shape[1] * W * 0.48)  # chars are ~2x taller than wide
s = cv2.resize(g, (W, h), interpolation=cv2.INTER_AREA).astype(float)
bg = cv2.resize(alpha, (W, h), interpolation=cv2.INTER_AREA) < 128
lo, hi = np.percentile(s[~bg], [2, 98])
s = np.clip((s - lo) / (hi - lo or 1), 0, 1)
s = 1 / (1 + np.exp(-CONTRAST * (s - 0.5)))  # s-curve for contrast
s = (s - s.min()) / (np.ptp(s) or 1)
s = np.clip((s - BLANK) / (1 - BLANK), 0, 1)
idx = np.ceil(s * (len(RAMP) - 1)).astype(int)
# blank spots in the hair get faint chars (. , : ;) following the hair's own texture
hs = cv2.resize(hair, (W, h), interpolation=cv2.INTER_AREA).astype(float)
top = int(h * HAIR_TOP)
hz = hs[:top][~bg[:top]]
if hz.size:
    lo2, hi2 = np.percentile(hz, [10, 90])
    ht = np.clip((hs - lo2) / (hi2 - lo2 or 1), 0, 1)
    fill = (ht * 4).astype(int) + 1  # 1..4
    sel = np.zeros_like(bg); sel[:top] = True
    sel &= ~bg & (idx == 0)
    idx[sel] = np.minimum(fill[sel], 4)
# blank spots on the silhouette's edge get a faint char so dark hair/jacket keep their outline
edge = ~bg & (cv2.dilate(bg.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0)
idx[edge & (idx == 0)] = 2
lines = ["".join(" " if bg[y, x] else RAMP[idx[y, x]] for x in range(W)).rstrip() for y in range(h)]
assert len(lines) == h and all(len(l) <= W for l in lines)
print("\n".join(lines).strip("\n"))  # trim only top/bottom blank rows; inner ones keep the face shape
