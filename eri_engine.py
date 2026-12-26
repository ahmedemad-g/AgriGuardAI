"""Environmental Risk Index (ERI) - weather channel of AgriGuard AI.

For each disease: a reading is FAVORABLE if air temperature is inside the disease
window and the moisture condition holds (RH >= 90 % is the proxy for leaf wetness).
ERI(0-1) = favorable readings in a row / k, with k = readings needed to cover the
wetness window of H hours = ceil(H * 60 / interval_minutes).
"""
import json, math, os
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
ORDER = {"NORMAL": 0, "WATCH": 1, "DANGER": 2}


def load(name):
    with open(os.path.join(HERE, name)) as f:
        return json.load(f)


def dew_point(t, rh):
    a, b = 17.625, 243.04  # Magnus, Alduchov & Eskridge 1996
    g = math.log(max(rh, 1e-3) / 100) + a * t / (b + t)
    return b * g / (a - g)


def calibrate(readings, cal):
    out = dict(readings)
    for k, c in cal.items():
        if k.startswith("_") or out.get(k) is None:
            continue
        out[k] = round(out[k] * c["scale"] + c["offset"], 2)
    return out


def two_point(raw1, ref1, raw2, ref2):
    scale = (ref2 - ref1) / (raw2 - raw1)
    return {"scale": round(scale, 5), "offset": round(ref1 - raw1 * scale, 4), "calibrated": True}


class ERI:
    def __init__(self, config=None):
        self.cfg = config or load("eri_config.json")
        self.k = {d: math.ceil(v["window_hours"] * 60 / self.cfg["interval_minutes"])
                  for d, v in self.cfg["diseases"].items()}
        self.run = {d: 0 for d in self.cfg["diseases"]}  # consecutive favorable readings

    def favorable(self, d, t, rh):
        c = self.cfg["diseases"][d]
        if t is None or rh is None or not (c["t_min"] <= t <= c["t_max"]):
            return False
        wet = self.cfg["wet_rh_percent"]
        if c["moisture"] == "wet":
            return rh >= wet
        return c["rh_min"] <= rh < wet  # humid air, no free water

    def update(self, t, rh):
        """Feed one reading. Missing data breaks the run (no guessing)."""
        scores = {}
        for d in self.run:
            self.run[d] = self.run[d] + 1 if self.favorable(d, t, rh) else 0
            scores[d] = round(min(1.0, self.run[d] / self.k[d]), 2)
        top = max(scores, key=scores.get)
        lv = self.cfg["levels"]
        level = "WATCH" if scores[top] >= lv["watch_at"] else "NORMAL"
        if lv.get("weather_can_issue_danger") and scores[top] >= lv["danger_at"]:
            level = "DANGER"
        return {"eri": scores[top], "top_disease": top if scores[top] > 0 else None,
                "scores": scores, "level": level,
                "dew_point_c": round(dew_point(t, rh), 1) if t is not None and rh else None}

    def state(self):
        return dict(self.run)

    def restore(self, state):
        for d, v in (state or {}).items():
            if d in self.run:
                self.run[d] = int(v)


def image_level(disease, confidence, cfg):
    ic = cfg["image_channel"]
    if disease is None or confidence is None:
        return "NORMAL"
    if disease == "no_leaf":
        return "NORMAL"  # no plant seen: the image says nothing, the weather decides
    if disease == "healthy":
        return "NORMAL" if confidence >= ic["watch_conf"] else "WATCH"
    if confidence >= ic["danger_conf"]:
        return "DANGER"
    return "WATCH"  # a possible disease, or low confidence


def final_level(image, weather):
    return max(image, weather, key=ORDER.get)
