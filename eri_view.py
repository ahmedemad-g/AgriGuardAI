"""Extra values for the web page and bot: soil temperature + last ERI logged by monitor.py."""
import csv
from datetime import datetime
import json, re, shutil, sys
from eri_engine import load, calibrate, dew_point, image_level, final_level
from monitor import LOG, soil_temp


def last_eri():
    try:
        with open(LOG, newline="") as f:
            row = list(csv.DictReader(f))[-1]
        age = (datetime.now() - datetime.fromisoformat(row["timestamp"])).total_seconds() / 60
        return {"eri": float(row["eri"]), "disease": row["top_disease"] or None,
                "level": row["weather_level"], "time": row["timestamp"][11:16],
                "stale": age > 20}
    except (OSError, IndexError, KeyError, ValueError):
        return None


def _ramp(x, lo, hi):
    return max(0.0, min(1.0, (x - lo) / (hi - lo)))


def _temp_score(t, c, floor):
    """0 outside [min,max]; 1 inside the optimum band; tapers to `floor` at the limits."""
    tmin, olo, ohi, tmax = c
    if t < tmin or t > tmax:
        return 0.0
    if t < olo:
        return floor + (1 - floor) * (t - tmin) / (olo - tmin)
    if t > ohi:
        return floor + (1 - floor) * (tmax - t) / (tmax - ohi)
    return 1.0


def ieri(data):
    """Instant ERI 0-100 per disease = temperature fit x wetness x (light for rusts)."""
    d = calibrate(data, load("calibration.json"))
    t, rh = d.get("temperature_c"), d.get("humidity_percent")
    if t is None or rh is None:
        return None
    cfg = load("ieri_config.json")
    dp = dew_point(t, rh)
    w = cfg["dew_point_wet"]
    wet = 1 - _ramp(t - dp, w["wet_at_depression_c"], w["dry_at_depression_c"])
    humid = _ramp(rh, cfg["mildew_rh"]["zero_at"], cfg["mildew_rh"]["full_at"])
    lg, light = cfg["light"], d.get("light_level")
    lf = 1.0 if light is None else 1 - (1 - lg["min_factor"]) * _ramp(light, lg["dark_below_percent"], lg["bright_above_percent"])
    per = {}
    for name, c in cfg["diseases"].items():
        m = wet if c["moisture"] == "leaf_wet" else humid
        per[name] = round(100 * _temp_score(t, c["cardinal"], cfg["edge_floor"]) * m * (lf if c["light"] else 1))
    top = max(per, key=per.get)
    level = next(label for lo, label in cfg["levels"] if per[top] >= lo)
    return {"ieri": per[top], "top": top if per[top] > 0 else None, "level": level,
            "per": per, "dew_point_c": round(dp, 1)}


def extras(data):
    return {**data, "soil_temperature_c": soil_temp(), "eri": last_eri(), "ieri": ieri(data)}


def text(data):
    """Readable message for the bot."""
    d = extras(data)
    i, e = d["ieri"], d["eri"]
    lines = [f"{label}: {d.get(key)}{unit}" for label, key, unit in (
        ("Temp", "temperature_c", " C"), ("Humidity", "humidity_percent", "%"),
        ("Soil moisture", "soil_moisture", "%"), ("Soil temp", "soil_temperature_c", " C"),
        ("Light", "light_level", "%"))]
    if i:
        lines.append(f"IERI (now): {i['ieri']}% {i['level']}")
        lines += [f"  {n}: {v}%" for n, v in i["per"].items()]
    else:
        lines.append("IERI: no data")
    lines.append(f"ERI ({e['time']}{', OLD' if e['stale'] else ''}): {e['eri']:.2f} {e['level']}" if e else "ERI: no data")
    return "\n".join(lines)


def with_final(result_text, sensors=None):
    """Append the combined level (image + latest ERI weather), same rule as monitor.py."""
    m = re.search(r"CLASSIFICATION:\s*(\w+)", result_text)
    c = re.search(r"CONFIDENCE:\s*([\d.]+)", result_text)
    if not (m and c):
        return result_text
    disease, conf = m.group(1).lower(), float(c.group(1))
    e = last_eri()
    weather = e["level"] if e and not e["stale"] else None
    image = image_level(disease, conf, load("eri_config.json"))
    final = final_level(image, weather or "NORMAL")
    if disease == "no_leaf" and final == "NORMAL":
        final = "UNKNOWN"
    note = f"image {image}, weather {weather or 'n/a (monitor off)'}"
    out = f"{result_text.rstrip()}\nFINAL LEVEL: {final} ({note})\n"
    save_scan(out, sensors)
    return out


def save_scan(text, sensors=None, img="test_images/scan.jpg"):
    """Keep the last scan (text, picture, sensors at that moment, model scores) for the PDF report."""
    try:
        agri = sys.modules.get("agriguard")
        probs = getattr(agri, "LAST", {}).get("scores") if agri else None
        with open("logs/last_scan.json", "w") as f:
            json.dump({"time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "text": text,
                       "sensors": sensors, "probs": probs}, f)
        shutil.copy(img, "logs/last_scan.jpg")
    except (OSError, TypeError, ValueError):
        pass
