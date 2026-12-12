"""Extract verified characters from references/ into web/public/illustrations/characters + manifest."""
import json, pathlib
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
ROOT = pathlib.Path(__file__).resolve().parent.parent
CAND, OUT = ROOT/"build"/"candidates", ROOT/"web"/"public"/"illustrations"
SRC = {"s5":"Cute_Flat_Dog_Character_Sheet-5.png","s6":"Modular_Cartoon_Dog_Character_Sheet-6.png",
       "s1":"Playful_Animal_Turnaround_Collection-1.png"}

def load(sheet, cid): return Image.open(CAND/sheet/f"c{cid:03d}.png")

FRACS = {3: [0.40, 0.66]}

def split_cols(im, n):
    """Split a merged candidate into n pieces at empty columns of its alpha mask."""
    a = np.asarray(im)[..., 3] > 0
    occ = a.sum(0) > 0
    runs, start = [], None
    for x, v in enumerate(occ):
        if v and start is None: start = x
        if not v and start is not None: runs.append((start, x)); start = None
    if start is not None: runs.append((start, len(occ)))
    runs = sorted(runs, key=lambda r: r[0] - r[1])[:n]; runs.sort()
    if len(runs) != n:  # touching neighbours: cut at least-occupied columns near the given fractions
        a_cols = a.sum(0); w = len(a_cols); cuts = [0]
        for f in FRACS[n]:
            lo, hi = int((f - .06) * w), int((f + .06) * w)
            cuts.append(lo + int(np.argmin(a_cols[lo:hi])))
        cuts.append(w)
        return [im.crop((x0, 0, x1, im.height)) for x0, x1 in zip(cuts, cuts[1:])]
    return [im.crop((x0, 0, x1, im.height)) for x0, x1 in runs]

def trim(im):
    box = im.getchannel("A").point(lambda v: 255 if v > 0 else 0).getbbox()
    return im.crop(box)

# (character, pose, sheet, candidate id, split index or None)
S5 = [("blue-dog","front","s5",1),("white-dog","front","s5",2),("black-dog","front","s5",4),("orange-dog","sit-look-up","s5",6),
 ("yellow-dog","front","s5",7),("black-dog","back","s5",8),("white-dog","back","s5",5),("blue-dog","look-up","s5",9),
 ("white-dog","paw-raise","s5",10),("black-dog","panting","s5",12),("orange-dog","play-bow","s5",13),("black-dog","sleep","s5",17),
 ("orange-dog","sit-look-up-large","s5",24),("blue-dog","front-large","s5",23),("white-dog","front-large","s5",21),("black-dog","happy-large","s5",25),("yellow-dog","happy-large","s5",26)]
S5_SPLIT = [("s5",3,["orange-dog","yellow-dog","blue-dog"],"back")]
S6 = [("orange-dog","front","s6",2),("orange-dog","back","s6",3),("white-dog","front","s6",5),("white-dog","back","s6",6),
 ("orange-dog","run","s6",10),("orange-dog","sit-look-up","s6",12),("yellow-dog","paw-raise","s6",14),("blue-dog","look-up","s6",9),
 ("white-dog","paw-raise","s6",8),("black-dog","run","s6",13),("orange-dog","sleep","s6",20),("blue-dog","sleep","s6",19),
 ("white-dog","sleep","s6",21),("black-dog","sleep","s6",18),("orange-dog","head","s6",24),("yellow-dog","head","s6",25),
 ("blue-dog","head","s6",22),("white-dog","head","s6",23),("black-dog","head","s6",26)]
S6_SPLIT = [("s6",7,["yellow-dog"]*2,["front","back"]),("s6",1,["blue-dog"]*2,["front","back"]),("s6",4,["black-dog"]*2,["front","back"])]
PROPS = [("paw-blue","s6",27),("paw-orange","s6",28),("sparks-amber","s6",30),("zzz-blue","s5",16),("bowl-blue","s5",30),
         ("bone-yellow","s5",29),("heart-coral","s5",28),("ball-orange","s5",31)]

items = []  # dict(character, animal, pose, sheet, image)
def add(ch, pose, sheet, im, animal="dog"):
    items.append(dict(character=ch, animal=animal, pose=pose, sheet=sheet, image=trim(im.convert("RGBA"))))
for ch, pose, sh, cid in S5 + S6: add(ch, pose, sh, load(sh, cid))
for sh, cid, chs, pose in S5_SPLIT:
    for ch, im in zip(chs, split_cols(load(sh, cid), len(chs))): add(ch, pose, sh, im)
for sh, cid, chs, poses in S6_SPLIT:
    for ch, p, im in zip(chs, poses, split_cols(load(sh, cid), len(chs))): add(ch, p, sh, im)

# sheet 1: rows = crow, parrot, dog, cat; columns = front, side, back (sorted by position)
import json as _j
boxes = _j.loads((CAND/"s1"/"_boxes.json").read_text())
rows = {}
for b in boxes:
    cy = (b["box"][1] + b["box"][3]) / 2
    rows.setdefault(min(range(4), key=lambda r: abs(cy - [150, 440, 750, 1080][r])), []).append(b)
names = ["crow", "parrot", "spotted-blue-dog", "orange-cat"]; animals = ["crow","parrot","dog","cat"]
for r, bs in sorted(rows.items()):
    for v, b in zip(["front","side","back"], sorted(bs, key=lambda b: b["box"][0])):
        add(names[r], v, "s1", load("s1", b["id"]), animals[r])

manifest, seen = [], {}
for it in items:
    base = f'{it["character"]}/{it["pose"]}'
    seen[base] = seen.get(base, 0) + 1
    suffix = "" if seen[base] == 1 else f"-{it['sheet']}"
    rel = f'characters/{base}{suffix}.webp'
    p = OUT / rel; p.parent.mkdir(parents=True, exist_ok=True)
    it["image"].save(p, "WEBP", quality=90, method=6)
    it["file"] = rel
    manifest.append(dict(id=f'{it["character"]}--{it["pose"]}{suffix}', character=it["character"], animal=it["animal"],
        pose=it["pose"], source=SRC[it["sheet"]], file=rel, size=list(it["image"].size)))
for name, sh, cid in PROPS:
    p = OUT / "props" / f"{name}.webp"; p.parent.mkdir(parents=True, exist_ok=True)
    trim(load(sh, cid).convert("RGBA")).save(p, "WEBP", quality=90, method=6)
(OUT / "manifest.json").write_text(json.dumps(manifest, indent=1))

# contact sheet on dark navy to expose fringes/holes
W, H, cols = 150, 150, 10
rowsn = (len(items) + cols - 1) // cols
sheet = Image.new("RGB", (cols * W, rowsn * (H + 14)), (30, 35, 64)); d = ImageDraw.Draw(sheet)
for i, it in enumerate(items):
    im = it["image"].copy(); im.thumbnail((W - 8, H - 8))
    x, y = (i % cols) * W, (i // cols) * (H + 14)
    sheet.paste(im, (x + (W - im.width) // 2, y + H - 4 - im.height), im)
    d.text((x + 2, y + H), f'{it["character"][:9]}/{it["pose"][:9]}', fill=(255, 255, 255))
sheet.save(ROOT / "build" / "contact_sheet.png"); print(len(items), "characters,", len(PROPS), "props")
