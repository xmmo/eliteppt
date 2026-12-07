"""Extract a template's background art and propose reserved zones (logo / ornament / wave).

Usage:
  python analyze_template.py TEMPLATE.pptx --out WORKDIR [--no-wave-cover] [--skip-preview]

Writes WORKDIR/template-bg.<ext>, WORKDIR/template-preview.png, WORKDIR/zones.json.
Zone proposals are heuristic (ink bounding boxes on the background image); always
verify them against template-preview.png and edit zones.json before relayout.
Requires: officecli on PATH, Pillow.
"""
import argparse
import io
import json
import os
import re
import subprocess
import sys
import zipfile

from PIL import Image


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        sys.exit("command failed: %s\n%s" % (" ".join(cmd), p.stderr or p.stdout))
    return p.stdout


def background_media(zf):
    """Largest image referenced by any slide master / layout / slide relationship."""
    best = None
    for name in zf.namelist():
        if re.match(r"ppt/(slideMasters|slideLayouts|slides)/_rels/.*\.rels$", name):
            xml = zf.read(name).decode("utf-8", "replace")
            for target in re.findall(r'Target="([^"]+)"', xml):
                if "/media/" not in target:
                    continue
                media = "ppt/" + target.split("../")[-1] if target.startswith("..") else target.lstrip("/")
                media = os.path.normpath(media).replace("\\", "/")
                if media not in zf.namelist():
                    continue
                size = zf.getinfo(media).file_size
                if best is None or size > best[1]:
                    best = (media, size)
    if best is None:
        medias = [n for n in zf.namelist() if n.startswith("ppt/media/")]
        if not medias:
            sys.exit("template has no media image; supply zones.json manually")
        best = (max(medias, key=lambda n: zf.getinfo(n).file_size), 0)
    return best[0]


def slide_size(zf):
    xml = zf.read("ppt/presentation.xml").decode("utf-8", "replace")
    m = re.search(r'<p:sldSz[^>]*cx="(\d+)"[^>]*cy="(\d+)"', xml)
    if not m:
        m = re.search(r'<p:sldSz[^>]*cy="(\d+)"[^>]*cx="(\d+)"', xml)
        return int(m.group(2)) / 360000.0, int(m.group(1)) / 360000.0
    return int(m.group(1)) / 360000.0, int(m.group(2)) / 360000.0


def ink_boxes(img):
    """Bounding boxes of non-white ink in three search regions (fractions of W/H)."""
    im = img.convert("RGB")
    if im.width > 1500:
        im = im.resize((1500, int(im.height * 1500 / im.width)))
    w, h = im.size
    px = im.load()
    regions = {"logo": (0.0, 0.35, 0.0, 0.30), "ornament": (0.70, 1.0, 0.0, 0.30), "wave": (0.0, 1.0, 0.60, 1.0)}
    boxes = {}
    for key, (x0f, x1f, y0f, y1f) in regions.items():
        x0, x1, y0, y1 = int(x0f * w), int(x1f * w), int(y0f * h), int(y1f * h)
        minx, miny, maxx, maxy = None, None, None, None
        for y in range(y0, y1):
            for x in range(x0, x1):
                r, g, b = px[x, y]
                if r < 235 or g < 235 or b < 235:
                    minx = x if minx is None else min(minx, x)
                    maxx = x if maxx is None else max(maxx, x)
                    miny = y if miny is None else min(miny, y)
                    maxy = y if maxy is None else max(maxy, y)
        boxes[key] = None if minx is None else (minx / w, miny / h, (maxx + 1) / w, (maxy + 1) / h)
    return boxes


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("template")
    ap.add_argument("--out", required=True)
    ap.add_argument("--no-wave-cover", action="store_true", help="reserve the bottom wave as a no-content zone")
    ap.add_argument("--skip-preview", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    with zipfile.ZipFile(a.template) as zf:
        media = background_media(zf)
        ext = os.path.splitext(media)[1] or ".png"
        bg_path = os.path.join(a.out, "template-bg" + ext)
        with open(bg_path, "wb") as f:
            f.write(zf.read(media))
        sw, sh = slide_size(zf)

    boxes = ink_boxes(Image.open(bg_path))
    zones = {"slide_w": round(sw, 2), "slide_h": round(sh, 2), "allow_wave_cover": not a.no_wave_cover}
    pad = 0.15  # safety margin: ink threshold misses faint anti-aliased edges
    for key in ("logo", "ornament"):
        b = boxes[key]
        zones[key] = [round(max(0.0, b[0] * sw - pad), 2), round(max(0.0, b[1] * sh - pad), 2),
                      round(min(sw, b[2] * sw + pad), 2), round(min(sh, b[3] * sh + pad), 2)] if b else None
    zones["wave_top"] = round(max(0.0, boxes["wave"][1] * sh - 0.2), 2) if boxes["wave"] else None
    zones_path = os.path.join(a.out, "zones.json")
    with io.open(zones_path, "w", encoding="utf-8") as f:
        json.dump(zones, f, ensure_ascii=False, indent=2)

    preview = os.path.join(a.out, "template-preview.png")
    if not a.skip_preview:
        run(["officecli", "view", a.template, "screenshot", "--grid", "4", "-o", preview])
    print("background: %s" % bg_path)
    print("zones: %s" % zones_path)
    print(json.dumps(zones, ensure_ascii=False))
    if not a.skip_preview:
        print("preview: %s  (verify zones visually before relayout)" % preview)


if __name__ == "__main__":
    main()
