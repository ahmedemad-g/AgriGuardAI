"""Is there a plant in the picture? Runs BEFORE the AI model.
Counts the share of pixels that are green/yellow-green with real colour (not grey walls, skin or dark areas).
Check one image:  python3 leaf_filter.py test_images/scan.jpg   (prints the numbers, to tune the limits)"""
import sys
import cv2
import numpy as np

MIN_LEAF_RATIO = 0.20    # share of pixels that must look like leaf (tune with the command above)
MIN_BRIGHTNESS = 45      # average brightness 0-255, darker than this = too dark to judge
HUE_RANGE = (22, 90)     # OpenCV hue: yellow-green .. green
MIN_SAT, MIN_VAL = 70, 50


def leaf_ratio(bgr):
    small = cv2.resize(bgr, (160, 120))
    hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    mask = (h >= HUE_RANGE[0]) & (h <= HUE_RANGE[1]) & (s >= MIN_SAT) & (v >= MIN_VAL)
    return float(mask.mean()), float(v.mean())


def check_leaf(bgr):
    """Returns (ok, reason)."""
    ratio, bright = leaf_ratio(bgr)
    if bright < MIN_BRIGHTNESS:
        return False, f"image too dark (brightness {bright:.0f})"
    if ratio < MIN_LEAF_RATIO:
        return False, f"no plant in the image (green {ratio * 100:.0f}%, need {MIN_LEAF_RATIO * 100:.0f}%)"
    return True, f"green {ratio * 100:.0f}%"


if __name__ == "__main__":
    for p in sys.argv[1:]:
        img = cv2.imread(p)
        print(p, "->", "cannot read" if img is None else check_leaf(img))
