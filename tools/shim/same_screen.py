"""Checks that a fresh screenshot still shows what an earlier one showed.

Experiment plans let the agent press a key or click only on a screen it has
looked at (ADR 0072). Looking at a screenshot takes the agent longer than a
few seconds, so the screen may have changed by the time of the key. This
script closes that gap: the agent picks, on the screenshot it looked at (A),
the region that decides what the screen is (for example the "Enter: start
game" prompt bar), takes a fresh screenshot (B) right before the key, and
the key is given only if this script prints "same" for that region.

Comparison: mean absolute difference of the RGB values in the region (0 to
255); "same" if it is at most --max-diff (default 12). The images are the
half-size screenshots of shot.ps1; the region is in their coordinates.

Usage: python tools/shim/same_screen.py A.png B.png --region X,Y,W,H [--max-diff N]
       python tools/shim/same_screen.py --self-check
Exit code 0 for "same", 1 for "different" or an error.
"""

import argparse
import os
import sys
import tempfile

from PIL import Image, ImageDraw


def region_diff(a_path, b_path, region):
    """Mean absolute RGB difference of the region in both images."""
    x, y, w, h = region
    with Image.open(a_path) as a, Image.open(b_path) as b:
        if a.size != b.size:
            raise ValueError(f"sizes differ: {a.size} and {b.size}")
        if w <= 0 or h <= 0 or x < 0 or y < 0 or x + w > a.size[0] or y + h > a.size[1]:
            raise ValueError(f"region {region} outside the image {a.size}")
        box = (x, y, x + w, y + h)
        pa = a.convert("RGB").crop(box).tobytes()
        pb = b.convert("RGB").crop(box).tobytes()
    return sum(abs(p - q) for p, q in zip(pa, pb)) / len(pa)


def parse_region(text):
    parts = text.split(",")
    if len(parts) != 4:
        raise ValueError("--region needs X,Y,W,H")
    return tuple(int(p) for p in parts)


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("a")
    ap.add_argument("b")
    ap.add_argument("--region", required=True)
    ap.add_argument("--max-diff", type=float, default=12.0)
    args = ap.parse_args(argv)
    try:
        d = region_diff(args.a, args.b, parse_region(args.region))
    except (OSError, ValueError) as e:
        print(f"error: {e} -> different")
        return False
    verdict = "same" if d <= args.max_diff else "different"
    print(f"region diff {d:.1f} (max {args.max_diff:g}) -> {verdict}")
    return verdict == "same"


def self_check():
    cases = []
    with tempfile.TemporaryDirectory() as tmp:
        def img(name, color, text_box=None, text_color=(255, 255, 255)):
            p = os.path.join(tmp, name)
            im = Image.new("RGB", (200, 100), color)
            if text_box:
                ImageDraw.Draw(im).rectangle(text_box, fill=text_color)
            im.save(p)
            return p

        a = img("a.png", (40, 40, 40), (120, 80, 190, 95))
        same = img("same.png", (40, 40, 40), (120, 80, 190, 95))
        bg_changed = img("bg.png", (200, 10, 10), (120, 80, 190, 95))
        prompt_gone = img("gone.png", (40, 40, 40))
        dialog = img("dialog.png", (40, 40, 40), (50, 20, 199, 99), (90, 90, 90))
        small = os.path.join(tmp, "small.png")
        Image.new("RGB", (100, 50)).save(small)
        r = "120,80,71,16"
        cases = [
            ("identical", [a, same, "--region", r], True),
            ("background changed outside the region", [a, bg_changed, "--region", r], True),
            ("prompt gone", [a, prompt_gone, "--region", r], False),
            ("dialog over the prompt", [a, dialog, "--region", r], False),
            ("sizes differ", [a, small, "--region", r], False),
            ("region outside", [a, same, "--region", "150,80,71,16"], False),
            ("bad region", [a, same, "--region", "1,2,3"], False),
            ("missing file", [a, os.path.join(tmp, "none.png"), "--region", r], False),
            ("background inside the region", [a, bg_changed, "--region", "0,0,50,50"], False),
        ]
        ok = True
        for name, args, expected in cases:
            got = main(args)
            m = got == expected
            ok &= m
            print(f"self-check {name!r}: same {got}, expected {expected} -> {'match' if m else 'MISMATCH'}")
    print("self-check: all cases as expected" if ok else "self-check: MISMATCH")
    return ok


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-check"]:
        sys.exit(0 if self_check() else 1)
    sys.exit(0 if main(sys.argv[1:]) else 1)
