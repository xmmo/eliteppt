"""Map a deck from design space into a template's safe zones and emit/apply an officecli batch.

Usage:
  python relayout.py DECK.pptx --zones zones.json --background template-bg.jpeg --out batch.json [--apply]

Design space convention (16:9, 33.87x19.05 cm; scaled linearly for other slide sizes):
  title band y 0.7-2.5, content y 2.5-18.95, left margin 1.2, right edge 32.65,
  footer rule y 18.35, footer text y 18.45. Author new decks in this space (see
  references/authoring.md) or feed an existing deck whose layout follows it.

The batch sets per-slide background=image:<background> plus x/y/width/height for every
top-level shape/textbox/picture. Colors, text and notes are untouched.
Requires: officecli on PATH.
"""
import argparse
import io
import json
import os
import subprocess
import sys


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        sys.exit("command failed: %s\n%s" % (" ".join(cmd), p.stderr or p.stdout))
    return p.stdout


def cm(v):
    s = str(v).strip()
    for suf, div in (("cm", 1.0), ("emu", 360000.0), ("pt", 28.3464567), ("in", 0.3937007874), ("px", 96.0 / 2.54)):
        if s.endswith(suf):
            return float(s[: -len(suf)]) / div
    return float(s) / 360000.0


def walk(n, shapes, slides):
    t = n.get("type")
    if t == "slide":
        slides.append(n["path"])
    if t in ("shape", "textbox", "picture"):
        shapes[n["path"]] = n
    for c in n.get("children") or []:
        walk(c, shapes, slides)


def geo(n):
    f = n["format"]
    return cm(f["x"]), cm(f["y"]), cm(f["width"]), cm(f["height"])


def sid(p):
    return int(p.split("@id=")[1].rstrip("]"))


def slide_of(p):
    return int(p.split("[")[1].split("]")[0])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("deck")
    ap.add_argument("--zones", required=True)
    ap.add_argument("--background", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()

    with io.open(a.zones, encoding="utf-8-sig") as f:
        z = json.load(f)
    W, H = z["slide_w"], z["slide_h"]
    kx, ky = W / 33.87, H / 19.05
    logo, orn = z.get("logo"), z.get("ornament")
    wave = z.get("wave_top")
    cover = z.get("allow_wave_cover", True)
    if not logo or not orn:
        sys.exit("zones.json needs logo and ornament boxes; verify template preview and fill them in")

    A0, A1, B1 = 0.7 * ky, 2.5 * ky, 18.95 * ky
    B0 = A1
    LEFT, RIGHT = 1.2 * kx, W - 1.2 * kx
    A2 = logo[3] + 0.4 * ky
    A3 = max(orn[3] + 0.85 * ky, A2 + 1.6 * ky)
    B2 = A3
    B3 = H - 0.3 * ky if cover else (wave - 0.3 * ky if wave else H - 0.3 * ky)
    sa = (A3 - A2) / (A1 - A0)
    sb = (B3 - B2) / (B1 - B0)

    def f(y):
        return A2 + (y - A0) * sa if y <= A1 else B2 + (y - B0) * sb

    shapes, slides = {}, []
    doc = json.loads(run(["officecli", "get", a.deck, "/", "--depth", "2", "--json"]))
    root = doc["data"]["results"][0]
    walk(root, shapes, slides)

    footer_y = None
    for p, n in shapes.items():
        x, y, w, h = geo(n)
        if h < 0.1 * ky and w > 0.8 * W and y > 0.9 * H:
            footer_y = y if footer_y is None else min(footer_y, y)
    if footer_y is None:
        footer_y = H - 0.5 * ky

    # picture slides: frame wraps picture, caption sits inside frame bottom
    special = {}
    left_factor = {}
    left_cut = {}
    for s in sorted({slide_of(p) for p in shapes}):
        pics = [p for p in shapes if slide_of(p) == s and shapes[p]["type"] == "picture"]
        if not pics:
            continue
        for pp in pics:
            px, py, pw, ph = geo(shapes[pp])
            frame = None
            for p, n in shapes.items():
                if slide_of(p) != s or n["type"] != "shape":
                    continue
                fx, fy, fw, fh = geo(n)
                if fx <= px - 0.05 and fy <= py - 0.05 and fx + fw >= px + pw + 0.05 and fy + fh >= py + ph + 0.05 \
                        and px - fx <= 1.0 * kx and py - fy <= 1.0 * ky:
                    frame = p
                    break
            if frame is None:
                continue
            fx, fy, fw, fh = geo(shapes[frame])
            pad_x, pad_top = px - fx, py - fy
            cap = None
            for p, n in shapes.items():
                if slide_of(p) != s or n["type"] != "textbox":
                    continue
                cx, cy, cw, ch = geo(n)
                if py + ph - 0.3 * ky < cy < fy + fh and cx > fx - 0.5 * kx:
                    cap = p
                    break
            cap_h = 0.45 * ky
            if cap:
                size = shapes[cap]["format"].get("size")
                if size:
                    cap_h = max(cap_h, float(str(size).replace("pt", "")) * 0.045)
            npw, nph = pw * sb, ph * sb
            nfw = npw + 2 * pad_x
            nfx = RIGHT - nfw
            nfy = f(fy)
            nfh = nph + pad_top + 0.075 * ky + cap_h + 0.10 * ky if cap else fh * sb
            if nfy + nfh > footer_y - 0.05 * ky:
                nfh = footer_y - 0.05 * ky - nfy
            special[pp] = (nfx + pad_x, nfy + pad_top, npw, nph)
            special[frame] = (nfx, nfy, nfw, nfh)
            if cap:
                special[cap] = (nfx + 0.10 * kx, nfy + pad_top + nph + 0.075 * ky, nfw - 0.20 * kx, cap_h)
            rights = []
            for p, n in shapes.items():
                if slide_of(p) != s or p in special:
                    continue
                x, y, w, h = geo(n)
                if x + w < fx - 0.2 * kx:
                    rights.append(x + w)
            if rights:
                left_factor[s] = (nfx - 0.58 * kx - LEFT) / (max(rights) - LEFT)
                left_cut[s] = fx - 0.2 * kx

    ops = [{"command": "set", "path": s, "props": {"background": "image:" + os.path.abspath(a.background)}} for s in slides]
    report = ["sa=%.4f sb=%.4f B3=%.2f footer_y=%.2f left_factor=%s" % (
        sa, sb, B3, footer_y, {k: round(v, 4) for k, v in left_factor.items()})]
    for p in sorted(shapes, key=lambda s: (slide_of(s), sid(s))):
        n = shapes[p]
        s = slide_of(p)
        x, y, w, h = geo(n)
        size = n["format"].get("size")
        pt = float(str(size).replace("pt", "")) if size else None
        if p in special:
            nx, ny, nw, nh = special[p]
        else:
            nx, nw = x, w
            if y < A1 and x + w > orn[0] - 0.1 * kx:
                if h >= 1.2 * ky:
                    nw = orn[0] - 0.1 * kx - x
                    ny, nh = f(y), f(y + h) - f(y)
                else:
                    ny, nh = orn[3] + 0.05 * ky, h * sa
            else:
                ny, nh = f(y), f(y + h) - f(y)
            if pt:
                nh = max(nh, pt * 0.045)
            if s in left_factor and x + w < left_cut[s]:
                k = left_factor[s]
                nx, nw = LEFT + (x - LEFT) * k, w * k
        ops.append({"command": "set", "path": p, "props": {
            "x": "%.2fcm" % nx, "y": "%.2fcm" % ny, "width": "%.2fcm" % nw, "height": "%.2fcm" % nh}})
        report.append("%s O(%.2f,%.2f,%.2f,%.2f) N(%.2f,%.2f,%.2f,%.2f)" % (p, x, y, w, h, nx, ny, nw, nh))

    with io.open(a.out, "w", encoding="utf-8") as f:
        json.dump(ops, f, ensure_ascii=False, indent=1)
    with io.open(a.out.replace(".json", "_report.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(report))
    print("ops=%d (slides=%d shapes=%d) sb=%.4f" % (len(ops), len(slides), len(shapes), sb))
    if a.apply:
        probe = next(op for op in ops if "y" in op["props"])
        for attempt in (1, 2):
            out = run(["officecli", "batch", a.deck, "--input", a.out, "--json"])
            run(["officecli", "save", a.deck])
            got = json.loads(run(["officecli", "get", a.deck, probe["path"], "--json"]))
            node = got["data"]["results"][0]
            if cm(node["format"].get("y", "-1cm")) == cm(probe["props"]["y"]):
                break
            print("attempt %d did not persist; retrying batch" % attempt)
        else:
            sys.exit("batch did not persist after 2 attempts; inspect resident state manually")
        tail = json.loads(out)
        print(json.dumps(tail.get("data", tail).get("summary", tail.get("data", tail)), ensure_ascii=False)[:400])


if __name__ == "__main__":
    main()
