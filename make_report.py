"""Builds the full PDF report (needs reportlab: .venv/bin/pip install reportlab).
Used by web.py (/report) and bot.py (Report button).  build(data, "logs/report.pdf")
Everything in it comes from the device's own files: the current reading, logs/eri_log.csv,
logs/last_scan.json/.jpg and the config files. Nothing is invented or simulated."""
import csv, json, os, re
from datetime import datetime
from eri_engine import image_level
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.graphics.shapes import Drawing, String, Rect
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, KeepTogether

GREEN, GREY = colors.HexColor("#1e6b3a"), colors.HexColor("#f2f5f3")
LEVEL_COLOR = {"NORMAL": "#1e8449", "WATCH": "#b9770e", "DANGER": "#b03a2e", "UNKNOWN": "#566573"}
ST = getSampleStyleSheet()
H1 = ParagraphStyle("h1", parent=ST["Title"], textColor=GREEN, fontSize=20, spaceAfter=2)
H2 = ParagraphStyle("h2", parent=ST["Heading2"], textColor=GREEN, fontSize=13, spaceBefore=10, spaceAfter=4)
P = ParagraphStyle("p", parent=ST["BodyText"], fontSize=9, leading=12)
KW = ParagraphStyle("kw", parent=P, keepWithNext=1)
SM = ParagraphStyle("sm", parent=P, fontSize=8, leading=10, textColor=colors.HexColor("#555555"))
CELL = ParagraphStyle("c", parent=P, fontSize=8, leading=10)


def num(v, nd=1, unit=""):
    try:
        return f"{float(v):.{nd}f}{unit}"
    except (TypeError, ValueError):
        return "n/a"


def pretty(name):
    return (name or "-").replace("_", " ")


def load_json(path, default=None):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def read_log(path="logs/eri_log.csv"):
    try:
        with open(path, newline="") as f:
            return list(csv.DictReader(f))
    except OSError:
        return []


def fl(r, k):
    try:
        return float(r[k])
    except (KeyError, TypeError, ValueError):
        return None


def table(rows, widths, header=True, zebra=True):
    t = Table([[c if not isinstance(c, str) else Paragraph(c, CELL) for c in r] for r in rows],
              colWidths=widths, repeatRows=1 if header else 0)
    style = [("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#c8d0cb")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
             ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]
    if header:
        style += [("BACKGROUND", (0, 0), (-1, 0), GREEN), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white)]
    if zebra:
        style += [("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, GREY])]
    t.setStyle(TableStyle(style))
    return t


def head_row(*names):
    return [Paragraph(f'<font color="white"><b>{n}</b></font>', CELL) for n in names]


def chart(title, series, ymin, ymax, colours, w=175 * mm, h=48 * mm):
    d = Drawing(w, h + 22)
    d.add(String(0, h + 10, title, fontSize=9, fillColor=GREEN))
    lp = LinePlot()
    lp.x, lp.y, lp.width, lp.height = 28, 16, w - 40, h - 14
    lp.data = series
    for i, c in enumerate(colours):
        lp.lines[i].strokeColor = colors.HexColor(c)
        lp.lines[i].strokeWidth = 1
    lp.yValueAxis.valueMin, lp.yValueAxis.valueMax = ymin, ymax
    lp.yValueAxis.labels.fontSize = lp.xValueAxis.labels.fontSize = 7
    lp.xValueAxis.labelTextFormat = "%.0f h"
    d.add(lp)
    return d


def level_tag(level):
    return f'<font color="{LEVEL_COLOR.get(level, "#566573")}"><b>{level}</b></font>'


def _bars(scores, w=110 * mm):
    """Horizontal bars of the model's score for each class (sorted)."""
    items = sorted(scores.items(), key=lambda kv: -kv[1])
    h = 14 * len(items) + 4
    d = Drawing(w, h)
    for i, (name, v) in enumerate(items):
        y = h - 14 * (i + 1)
        d.add(String(0, y + 2, pretty(name), fontSize=8, fontName="Helvetica"))
        d.add(Rect(60, y, (w - 100) * v / 100, 9, fillColor=GREEN if i == 0 else colors.HexColor("#9fb8a8"), strokeColor=None))
        d.add(String(64 + (w - 100) * v / 100, y + 2, f"{v:.1f} %", fontSize=8, fontName="Helvetica"))
    return d


def scan_section(S, scan, cfg, scan_mode):
    S.append(Paragraph("2. Leaf scan analysis", H2))
    if not scan:
        S.append(Paragraph("No scan has been made from the web page or the bot yet.", P))
        return
    text = scan.get("text") or ""
    m = re.search(r"CLASSIFICATION:\s*(\w+)", text)
    c = re.search(r"CONFIDENCE:\s*([\d.]+)", text)
    st = re.search(r"PLANT STATUS:\s*(\w+)", text)
    fin = re.search(r"FINAL LEVEL:\s*(\w+)\s*(\(.*\))?", text)
    disease = m.group(1).lower() if m else None
    conf = float(c.group(1)) if c else None
    age = ""
    try:
        mins = (datetime.now() - datetime.strptime(scan["time"], "%Y-%m-%d %H:%M:%S")).total_seconds() / 60
        if not scan_mode and mins > 5:
            age = f" <b>(scan is {mins / 60:.1f} h old)</b>" if mins > 90 else f" <b>({mins:.0f} min old)</b>"
    except (KeyError, ValueError):
        pass
    img_lvl = image_level(disease, conf, cfg) if disease and conf is not None and cfg else "n/a"
    ic = cfg.get("image_channel", {})

    v = [head_row("Result", "Value")]
    v.append(["Scanned at", scan.get("time", "") + age])
    v.append(["Classification", f"<b>{pretty(disease).upper()}</b>" if disease else "n/a"])
    v.append(["Model confidence", num(conf, 1, " %") if conf is not None else "n/a"])
    v.append(["Plant status (decision engine)", st.group(1) if st else "n/a"])
    v.append(["Final level", level_tag(fin.group(1)) + " " + (fin.group(2) or "") if fin else "n/a"])
    S.append(table(v, [55 * mm, 120 * mm]))
    S.append(Spacer(1, 6))

    # picture + image checks
    left = ""
    info = []
    if os.path.exists("logs/last_scan.jpg"):
        try:
            from PIL import Image as PILImage
            w0, h0 = PILImage.open("logs/last_scan.jpg").size
            info.append(["Image size", f"{w0} x {h0} px"])
            left = Image("logs/last_scan.jpg", width=85 * mm, height=65 * mm, kind="proportional")
        except Exception:
            pass
        try:
            import cv2
            from leaf_filter import leaf_ratio, MIN_LEAF_RATIO, MIN_BRIGHTNESS
            ratio, bright = leaf_ratio(cv2.imread("logs/last_scan.jpg"))
            info.append(["Green (plant) pixels", f"{ratio * 100:.0f} %  (needs {MIN_LEAF_RATIO * 100:.0f} %)"])
            info.append(["Brightness", f"{bright:.0f} / 255  (needs {MIN_BRIGHTNESS})"])
            ok = bright >= MIN_BRIGHTNESS and ratio >= MIN_LEAF_RATIO
            info.append(["Leaf filter", "PASSED - model ran" if ok else "REJECTED - no leaf, model did not run"])
        except Exception:
            info.append(["Leaf filter", "not available"])
    right = table([head_row("Image check", "Value")] + info, [30 * mm, 55 * mm]) if info else ""
    t = Table([[left, right]], colWidths=[90 * mm, 85 * mm])
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
    S.append(t)
    S.append(Spacer(1, 6))

    # class scores
    probs = scan.get("probs")
    if probs:
        ordered = sorted(probs.values(), reverse=True)
        S.append(Paragraph("<b>Model score for each class</b> (the five scores add up to 100 %)", KW))
        S.append(_bars(probs))
        S.append(Paragraph(f"Gap between the best and second-best class: <b>{ordered[0] - ordered[1]:.1f} points</b>. "
                           "A small gap means the model is torn between two classes. A high score never proves the picture shows a leaf: "
                           "the model always picks one of its five classes, which is why the leaf filter runs first.", SM))
    else:
        S.append(Paragraph("Class scores are not available (the leaf filter rejected the picture, or the scan predates this feature).", SM))

    # decision logic
    S.append(Paragraph("<b>How the level was decided</b>", KW))
    if disease == "no_leaf":
        why = "No plant was found, so the image says nothing; the weather index alone decides (shown as UNKNOWN if it is also quiet)."
    elif disease == "healthy":
        why = (f"Healthy at {num(conf, 1)} %: NORMAL when the confidence is at least {ic.get('watch_conf')} %, otherwise WATCH.")
    else:
        why = (f"A disease class at {num(conf, 1)} %: DANGER when the confidence is at least {ic.get('danger_conf')} %, otherwise WATCH.")
    eri = (scan.get("sensors") or {}).get("eri")
    weather = eri["level"] if eri and not eri.get("stale") else None
    dl = [head_row("Step", "Result", "Rule")]
    dl.append(["Image channel", level_tag(img_lvl), why])
    dl.append(["Weather channel (ERI)", level_tag(weather) if weather else "n/a (monitor not running)",
               "Accumulated favourable weather; WATCH from 0.5, never DANGER."])
    dl.append(["Final level", level_tag(fin.group(1)) if fin else "n/a", "The higher of the two channels."])
    S.append(table(dl, [32 * mm, 38 * mm, 105 * mm]))
    S.append(Spacer(1, 6))

    # full decision-engine output
    S.append(Paragraph("<b>Full output of the system</b>", KW))
    raw = text.replace("&", "&amp;").replace("<", "&lt;").replace("\n", "<br/>")
    S.append(Paragraph(f'<font name="Courier" size="7.5">{raw}</font>', P))
    S.append(Paragraph("One picture cannot confirm a disease. Treat the result as a prompt to inspect the plant, "
                       "and compare it with the weather indices below.", SM))


def _age_note(row):
    try:
        mins = (datetime.now() - datetime.fromisoformat(row["timestamp"])).total_seconds() / 60
    except (KeyError, ValueError):
        return ""
    return f" <b>(old: {mins / 60:.0f} h ago, monitor not running)</b>" if mins > 20 else ""


def build(data, path="logs/report.pdf", scan_mode=False):
    cfg, icfg = load_json("eri_config.json", {}), load_json("ieri_config.json", {})
    cal = load_json("calibration.json", {})
    rows = read_log()
    scan = load_json("logs/last_scan.json")
    if scan_mode:
        if not scan:
            raise RuntimeError("no scan has been made yet")
        data = scan.get("sensors") or {}
    now = datetime.now()
    S = []

    S.append(Paragraph("AgriGuard AI - Leaf Scan Report" if scan_mode else "AgriGuard AI - Field Report", H1))
    S.append(Paragraph(f"Wheat disease early-warning station (Raspberry Pi 5) | generated {now:%Y-%m-%d %H:%M}", SM))
    S.append(Spacer(1, 6))

    # 1. Summary ------------------------------------------------------------
    eri_now, ieri_now = data.get("eri"), data.get("ieri")
    last = rows[-1] if rows else None
    final = last["final_level"] if last else "UNKNOWN"
    S.append(Paragraph("1. Summary", H2))
    summ = [head_row("Item", "Value", "Meaning")]
    summ.append(["Latest station level (monitor.py)", level_tag(final) + (f" at {last['timestamp'][:16]}" + _age_note(last) if last else " (no monitor data)"),
                 "Image result and weather index combined; the higher one wins."])
    summ.append(["IERI right now", f"{ieri_now['ieri']}% {level_tag(ieri_now['level'])}" if ieri_now else "n/a",
                 "How favourable the weather is this instant, for the worst disease."])
    summ.append(["ERI (accumulated)", f"{num(eri_now['eri'], 2)} {level_tag(eri_now['level'])}" if eri_now else "n/a",
                 "Share of the infection window filled by consecutive favourable readings (0-1); WATCH from 0.5."])
    S.append(table(summ, [48 * mm, 52 * mm, 75 * mm]))

    scan_section(S, scan, cfg, scan_mode)

    # 3. Current readings -----------------------------------------------------
    S.append(Paragraph(("3. Sensor readings at the scan" if scan_mode else "3. Current sensor readings"), H2))
    rd = [head_row("Sensor", "Reading", "Used in the risk indices?")]
    for label, key, unit, used in (
            ("Air temperature (DHT22)", "temperature_c", " C", "Yes (ERI and IERI)"),
            ("Air humidity (DHT22)", "humidity_percent", " %", "Yes (ERI and IERI)"),
            ("Soil temperature (DS18B20)", "soil_temperature_c", " C", "Recorded only"),
            ("Soil moisture", "soil_moisture", " %", "Recorded only"),
            ("Light", "light_level", " %", "IERI, rust diseases only")):
        rd.append([label, num(data.get(key), 1, unit), used])
    if ieri_now:
        rd.append(["Dew point (computed)", num(ieri_now.get("dew_point_c"), 1, " C"), "Used to estimate leaf wetness"])
    S.append(table(rd, [60 * mm, 40 * mm, 75 * mm]))

    # 3. Disease conditions -----------------------------------------------------
    S.append(Paragraph("4. Disease-by-disease conditions", H2))
    scores = {}
    if last:
        try:
            scores = json.loads(last.get("scores") or "{}")
        except ValueError:
            pass
    dz = [head_row("Disease", "Temp. limits", "Needs", "Window", "ERI (last record)", "IERI now", "Basis")]
    for name, c in cfg.get("diseases", {}).items():
        need = "leaf wetness (RH >= %s%%)" % cfg.get("wet_rh_percent", 90) if c["moisture"] == "wet" \
            else "humid air (RH %s-%s%%)" % (c.get("rh_min"), cfg.get("wet_rh_percent", 90))
        per = ieri_now["per"].get(name) if ieri_now else None
        dz.append([pretty(name), f"{c['t_min']}-{c['t_max']} C", need, f"{c['window_hours']} h",
                   num(scores.get(name), 2) if scores else "n/a", f"{per}%" if per is not None else "n/a",
                   "from literature" if c.get("verified") else "<b>assumed</b>"])
    S.append(table(dz, [24 * mm, 22 * mm, 38 * mm, 18 * mm, 24 * mm, 18 * mm, 31 * mm]))
    S.append(Paragraph("Temperature limits follow the project poster, Table 3. Rows marked <b>assumed</b> use a humidity limit or window "
                       "length that the poster does not give. These indices describe conditions favourable to infection, "
                       "not a confirmed infection.", SM))

    # 5. History --------------------------------------------------------------------
    S.append(Paragraph("5. Monitoring history (logs/eri_log.csv)", H2))
    if not rows:
        S.append(Paragraph("No monitor data yet. Start <b>monitor.py</b> to record one reading every 15 minutes.", P))
    else:
        n = len(rows)
        watch = sum(1 for r in rows if r.get("weather_level") == "WATCH")
        finals = {}
        for r in rows:
            finals[r["final_level"]] = finals.get(r["final_level"], 0) + 1
        classes = {}
        for r in rows:
            classes[r["disease"] or "none"] = classes.get(r["disease"] or "none", 0) + 1
        peak = {}
        for r in rows:
            try:
                for k, v in json.loads(r.get("scores") or "{}").items():
                    peak[k] = max(peak.get(k, 0), v)
            except ValueError:
                pass

        def stat(k):
            v = [x for x in (fl(r, k) for r in rows) if x is not None]
            return (min(v), sum(v) / len(v), max(v)) if v else None
        hs = [head_row("Item", "Value")]
        hs.append(["Period", f"{rows[0]['timestamp'][:16]}  to  {rows[-1]['timestamp'][:16]}"])
        hs.append(["Records", f"{n}  (one every {cfg.get('interval_minutes', 15)} min = {n * cfg.get('interval_minutes', 15) / 60:.1f} h)"])
        hs.append(["Weather WATCH records", f"{watch}  ({100 * watch / n:.1f} %)"])
        hs.append(["Final level counts", ", ".join(f"{k}: {v}" for k, v in sorted(finals.items()))])
        hs.append(["AI classes seen", ", ".join(f"{pretty(k)}: {v}" for k, v in sorted(classes.items()))])
        hs.append(["Highest ERI per disease", ", ".join(f"{pretty(k)} {v:.2f}" for k, v in peak.items()) or "n/a"])
        for label, k, unit in (("Air temperature", "temperature_c", " C"), ("Air humidity", "humidity_percent", " %"),
                               ("Soil temperature", "soil_temperature_c", " C"), ("Soil moisture", "soil_moisture", " %"),
                               ("Light", "light_level", " %")):
            s = stat(k)
            hs.append([label + " (min / mean / max)", " / ".join(num(x, 1) for x in s) + unit if s else "n/a"])
        S.append(table(hs, [55 * mm, 120 * mm]))

        win = rows[-192:]
        t0 = datetime.fromisoformat(win[0]["timestamp"])
        xs = [(datetime.fromisoformat(r["timestamp"]) - t0).total_seconds() / 3600 for r in win]

        def ser(k):
            return [(x, fl(r, k)) for x, r in zip(xs, win) if fl(r, k) is not None]
        S.append(Spacer(1, 6))
        if len(win) > 3 and xs[-1] >= 1:
            S.append(KeepTogether([chart(f"Air temperature (C), last {len(win)} records", [ser("temperature_c")], 0, 45, ["#c0392b"])]))
            S.append(KeepTogether([chart("Air humidity (%)", [ser("humidity_percent")], 0, 100, ["#2471a3"])]))
            S.append(KeepTogether([chart("ERI (0-1), WATCH at 0.5", [ser("eri")], 0, 1, ["#1e8449"])]))
        if not (len(win) > 3 and xs[-1] >= 1):
            S.append(Paragraph("Charts appear after at least one hour of monitor data.", SM))
        S.append(Paragraph("Last records", H2))
        lr = [head_row("Time", "T C", "RH %", "Soil T", "Light", "AI result", "Conf %", "ERI", "Final")]
        for r in rows[-15:]:
            lr.append([r["timestamp"][5:16], num(fl(r, "temperature_c")), num(fl(r, "humidity_percent")),
                       num(fl(r, "soil_temperature_c")), num(fl(r, "light_level")), pretty(r.get("disease")),
                       num(fl(r, "confidence"), 0), num(fl(r, "eri"), 2), r.get("final_level", "")])
        S.append(table(lr, [27 * mm, 14 * mm, 15 * mm, 16 * mm, 15 * mm, 30 * mm, 15 * mm, 14 * mm, 22 * mm]))

    # 6. Method and limits -------------------------------------------------------------
    S.append(Paragraph("6. Method and limitations", H2))
    uncal = [k for k, v in cal.items() if isinstance(v, dict) and not v.get("calibrated")]
    unver = [pretty(k) for k, v in cfg.get("diseases", {}).items() if not v.get("verified")]
    notes = [
        "<b>Image channel:</b> a leaf filter checks that the picture contains a plant, then a YOLO classifier (5 classes, 97.43 % top-1 accuracy on its held-out test set) names the leaf state. Pictures with no leaf do not change the level.",
        f"<b>ERI:</b> one reading every {cfg.get('interval_minutes', 15)} minutes; a run of consecutive favourable readings divided by the readings the disease window needs. One unfavourable or missing reading resets the run. The weather channel can raise WATCH only, never DANGER.",
        "<b>IERI:</b> instant score per disease = temperature fit x wetness (from the dew point) x a light factor for the rusts. It is a separate index and not part of the poster method.",
        "<b>Leaf wetness</b> is estimated from air humidity and dew point; the station has no leaf-wetness sensor.",
    ]
    if uncal:
        notes.append("<b>Calibration:</b> not yet done for " + ", ".join(pretty(k) for k in uncal) + " (readings are raw).")
    if unver:
        notes.append("<b>Assumed limits:</b> some limits for " + ", ".join(unver) + " are assumptions pending a reference.")
    notes.append("Soil moisture and soil temperature are recorded but do not enter the risk calculation.")
    for t in notes:
        S.append(Paragraph("- " + t, P))

    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(colors.grey)
        canvas.drawString(18 * mm, 10 * mm, f"AgriGuard AI report | {now:%Y-%m-%d %H:%M}")
        canvas.drawRightString(192 * mm, 10 * mm, f"Page {doc.page}")
        canvas.restoreState()
    SimpleDocTemplate(path, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=15 * mm, bottomMargin=16 * mm,
                      title="AgriGuard AI report").build(S, onFirstPage=footer, onLaterPages=footer)
    return path
