"""Find individual characters in each reference sheet. Writes candidates + numbered overlays."""
import sys, json, pathlib
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
ROOT = pathlib.Path(__file__).resolve().parent.parent
REF, WORK = ROOT/"references", ROOT/"build"/"candidates"
SHEETS = {"s5":"Cute_Flat_Dog_Character_Sheet-5.png","s7":"Dog_Character_Sheet_in_Flat_Style-7.png",
          "s6":"Modular_Cartoon_Dog_Character_Sheet-6.png","s1":"Playful_Animal_Turnaround_Collection-1.png"}

def fg_mask(a, blue):
    h, w, _ = a.shape
    border = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]]).reshape(-1, 3)
    bg = np.median(border, axis=0)
    d = np.sqrt(((a - bg) ** 2).sum(2))
    if blue:
        lum, lbg = a.sum(2) / 3, bg.sum() / 3
        shadow = ((a[..., 2] - a[..., 0]) > 70) & (lum < lbg - 8) & (lum > lbg - 60) & (d < 75)
        return (d > 38) & ~shadow, bg
    lum, lbg = a.sum(2) / 3, bg.sum() / 3
    ratio = a[..., 2] / np.maximum(a[..., 0], 1)
    shadow = (ratio < 0.95) & (lum < lbg - 5) & (lum > lbg - 50) & (d < 48)
    return (d > 13) & ~shadow, bg

def run(key):
    im = Image.open(REF / SHEETS[key]).convert("RGB")
    a = np.asarray(im).astype(float)
    m, bg = fg_mask(a, key == "s1")
    m = ndi.binary_opening(m, iterations=1)
    m = ndi.binary_closing(m, iterations=2)
    lab, n = ndi.label(ndi.binary_dilation(m, iterations=6))
    out = WORK / key; out.mkdir(parents=True, exist_ok=True)
    ov = im.copy(); dr = ImageDraw.Draw(ov); info = []
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        comp = (lab[sl] == i) & m[sl]
        if comp.sum() < 600: continue
        comp = ndi.binary_fill_holes(comp)
        y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
        rgba = np.dstack([np.asarray(im)[sl], (comp * 255).astype(np.uint8)])
        Image.fromarray(rgba, "RGBA").save(out / f"c{i:03d}.png")
        info.append(dict(id=i, box=[x0, y0, x1, y1], area=int(comp.sum())))
        dr.rectangle([x0, y0, x1, y1], outline=(0, 160, 0), width=2)
        dr.text((x0 + 3, y0 + 3), str(i), fill=(255, 255, 255) if key == "s1" else (0, 0, 0))
    ov.save(out / "_overlay.png"); (out / "_boxes.json").write_text(json.dumps(info))
    print(key, len(info), "candidates")
for k in SHEETS: run(k)
