"""Checks that a fresh screenshot still shows what an earlier one showed.

Experiment plans let the agent press a key or click only on a screen it has
looked at (ADR 0072). Looking at a screenshot takes the agent longer than a
few seconds, so the screen may have changed by the time of the key. This
script narrows that gap: the agent picks, on the screenshot it looked at (A),
the regions that decide what the screen is (tight around the prompt text
that names the key, or a button's label; plus, on a static screen, the
screen's centre), takes a fresh screenshot (B) right before the key, and
the key is given only if this script exits 0 ("same") for every region.

A region is "same" only if both hold (images are the half-size screenshots
of shot.ps1; regions are in their coordinates):
- the mean absolute RGB difference is at most --max-diff (default 12), and
- at most --max-changed percent (default 1) of its pixels changed by more
  than 40 in any colour channel (catches thin text that vanished, which
  barely moves the mean of a larger region).

B must be a different file from A, newer than A, and at most --max-age
seconds old (default 5), so a stale or failed capture is never compared.

Usage: python tools/shim/same_screen.py A.png B.png --region X,Y,W,H [--region ...]
           [--max-diff N] [--max-changed P] [--max-age S]
       python tools/shim/same_screen.py --self-check
Exit code 0 for "same"; 1 for "different" or an error (2 for a usage error).
"""

import argparse
import os
import sys
import tempfile
import time

from PIL import Image, ImageChops, ImageDraw

PIXEL_LIMIT = 40


def region_stats(a, b, region):
    """(mean absolute difference, percent of pixels changed > PIXEL_LIMIT)."""
    x, y, w, h = region
    if w <= 0 or h <= 0 or x < 0 or y < 0 or x + w > a.size[0] or y + h > a.size[1]:
        raise ValueError(f"region {region} outside the image {a.size}")
    box = (x, y, x + w, y + h)
    diff = ImageChops.difference(a.crop(box), b.crop(box))
    hist = diff.histogram()  # 3 x 256 bins
    total = w * h * 3
    mean = sum(i * n for c in range(3) for i, n in enumerate(hist[c * 256:(c + 1) * 256])) / total
    r, g, bl = diff.split()
    mx = ImageChops.lighter(ImageChops.lighter(r, g), bl)
    changed = sum(mx.histogram()[PIXEL_LIMIT + 1:])
    return mean, 100.0 * changed / (w * h)


def parse_region(text):
    parts = text.split(",")
    if len(parts) != 4:
        raise ValueError("--region needs X,Y,W,H")
    return tuple(int(p) for p in parts)


def main(argv, now=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("a")
    ap.add_argument("b")
    ap.add_argument("--region", action="append", required=True)
    ap.add_argument("--max-diff", type=float, default=12.0)
    ap.add_argument("--max-changed", type=float, default=1.0)
    ap.add_argument("--max-age", type=float, default=5.0)
    args = ap.parse_args(argv)
    now = time.time() if now is None else now
    try:
        if os.path.abspath(args.a).lower() == os.path.abspath(args.b).lower():
            raise ValueError("A and B are the same file")
        ma, mb = os.path.getmtime(args.a), os.path.getmtime(args.b)
        if mb <= ma:
            raise ValueError("B is not newer than A")
        if now - mb > args.max_age:
            raise ValueError(f"B is {now - mb:.0f} s old (max {args.max_age:g})")
        regions = [parse_region(r) for r in args.region]
        with Image.open(args.a) as ia, Image.open(args.b) as ib:
            if ia.size != ib.size:
                raise ValueError(f"sizes differ: {ia.size} and {ib.size}")
            a, b = ia.convert("RGB"), ib.convert("RGB")
            ok = True
            for reg in regions:
                mean, pct = region_stats(a, b, reg)
                same = mean <= args.max_diff and pct <= args.max_changed
                ok &= same
                print(f"region {','.join(map(str, reg))}: mean diff {mean:.1f} (max {args.max_diff:g}), "
                      f"changed {pct:.1f} % (max {args.max_changed:g}) -> {'same' if same else 'different'}")
    except (OSError, ValueError) as e:
        print(f"error: {e} -> different")
        return False
    print("same" if ok else "different")
    return ok


def self_check():
    ok = True
    with tempfile.TemporaryDirectory() as tmp:
        t0 = time.time() - 100

        def img(name, age, color=(30, 30, 30), boxes=()):
            p = os.path.join(tmp, name)
            im = Image.new("RGB", (960, 540), color)
            d = ImageDraw.Draw(im)
            for box, fill in boxes:
                d.rectangle(box, fill=fill)
            im.save(p)
            os.utime(p, (t0 + age, t0 + age))
            return p

        bar = ((0, 500, 959, 539), (20, 20, 20))
        text = ((700, 512, 829, 527), (240, 240, 240))
        # thin "text": a few 1-px strokes inside the text box
        strokes = [((700 + 9 * i, 512, 701 + 9 * i, 527), (240, 240, 240)) for i in range(14)]
        a = img("a.png", 0, boxes=[bar, *strokes])
        same = img("same.png", 98, boxes=[bar, *strokes])
        text_gone = img("gone.png", 98, boxes=[bar])
        fade = img("fade.png", 98, color=(36, 36, 36), boxes=[((0, 500, 959, 539), (26, 26, 26)),
                                                               *[(bx, (245, 245, 245)) for bx, _ in strokes]])
        modal = img("modal.png", 98, boxes=[bar, *strokes, ((240, 135, 719, 404), (200, 200, 200))])
        old = img("old.png", 50, boxes=[bar, *strokes])
        older_than_a = img("older.png", -5, boxes=[bar, *strokes])
        small = os.path.join(tmp, "small.png")
        Image.new("RGB", (100, 50)).save(small)
        os.utime(small, (t0 + 98, t0 + 98))
        wide = "300,505,600,30"
        tight = "695,508,140,24"
        centre = "240,135,480,270"
        now = t0 + 100
        cases = [
            ("identical, tight region", [a, same, "--region", tight], True),
            ("thin text gone, wide region (pixel criterion)", [a, text_gone, "--region", wide], False),
            ("thin text gone, tight region", [a, text_gone, "--region", tight], False),
            ("slight fade (+6)", [a, fade, "--region", tight], True),
            ("stronger fade (+32)", [a, img("fade2.png", 98, color=(62, 62, 62), boxes=[((0, 500, 959, 539), (52, 52, 52)), *strokes]), "--region", tight], False),
            ("modal in the centre, prompt region only", [a, modal, "--region", tight], True),
            ("modal in the centre, prompt and centre regions", [a, modal, "--region", tight, "--region", centre], False),
            ("A and B the same file", [a, a, "--region", tight], False),
            ("B stale (50 s old)", [a, old, "--region", tight], False),
            ("B older than A", [a, older_than_a, "--region", tight], False),
            ("sizes differ", [a, small, "--region", tight], False),
            ("region outside", [a, same, "--region", "900,500,100,30"], False),
            ("bad region", [a, same, "--region", "1,2,3"], False),
            ("missing file", [a, os.path.join(tmp, "none.png"), "--region", tight], False),
        ]
        for name, args, expected in cases:
            got = main(args, now=now)
            m = got == expected
            ok &= m
            print(f"self-check {name!r}: same {got}, expected {expected} -> {'match' if m else 'MISMATCH'}")
    print("self-check: all cases as expected" if ok else "self-check: MISMATCH")
    return ok


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-check"]:
        sys.exit(0 if self_check() else 1)
    sys.exit(0 if main(sys.argv[1:]) else 1)
