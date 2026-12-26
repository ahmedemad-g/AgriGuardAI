"""Timed station: every 15 min photograph a leaf, read sensors, compute ERI,
combine with the AI result and log one CSV row.   Run: python3 monitor.py
Test without hardware: python3 monitor.py --simulate --interval 1 --count 5
Ctrl+C stops it; the ERI state is saved so a restart does not lose the window."""
import argparse, csv, json, glob, os, time
from datetime import datetime
from eri_engine import ERI, load, calibrate, final_level, image_level

LOG, STATE = "logs/eri_log.csv", "logs/eri_state.json"
COLS = ["timestamp", "temperature_c", "humidity_percent", "soil_temperature_c", "soil_moisture",
        "light_level", "disease", "confidence", "eri", "top_disease", "weather_level",
        "image_level", "final_level", "scores"]


def soil_temp():  # DS18B20 on 1-Wire
    for p in glob.glob("/sys/bus/w1/devices/28-*/temperature"):
        try:
            return int(open(p).read()) / 1000
        except Exception:
            pass
    return None


def hardware():
    g = {"__name__": "agriguard_run"}
    exec(open("run.py").read().replace("\nmain()", ""), g)   # same trick as web.py
    import cv2
    from agriguard import classify_image

    def read():
        d = g["SensorDataManager"]().get_data()
        d["soil_temperature_c"] = soil_temp()
        return d

    def photo():
        c = cv2.VideoCapture(0)
        [c.read() for _ in range(10)]
        ok, frame = c.read()
        c.release()
        if not (ok and cv2.imwrite("test_images/scan.jpg", frame)):
            raise RuntimeError("camera")
        return classify_image("test_images/scan.jpg")
    return read, photo


def simulated():
    import random
    n = {"i": 0}

    def read():
        n["i"] += 1
        return {"temperature_c": 10 + random.random(), "humidity_percent": 93,
                "soil_temperature_c": 12.0, "soil_moisture": 40.0, "light_level": 50.0}
    return read, lambda: ("healthy", 99.0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--simulate", action="store_true")
    ap.add_argument("--interval", type=float, default=None, help="minutes (default: eri_config.json)")
    ap.add_argument("--count", type=int, default=0, help="stop after N records (0 = forever)")
    a = ap.parse_args()
    cfg, cal = load("eri_config.json"), load("calibration.json")
    minutes = a.interval or cfg["interval_minutes"]
    eri = ERI(cfg)
    if os.path.exists(STATE):
        eri.restore(json.load(open(STATE)))
    read, photo = simulated() if a.simulate else hardware()
    os.makedirs("logs", exist_ok=True)
    new = not os.path.exists(LOG)
    n = 0
    with open(LOG, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(COLS)
        while True:
            t0 = time.time()
            try:
                s = calibrate(read(), cal)
                try:
                    disease, conf = photo()
                except Exception as e:
                    print("camera/AI error:", e)
                    disease, conf = None, None
                r = eri.update(s.get("temperature_c"), s.get("humidity_percent"))
                il = image_level(disease, conf, cfg) if disease else "NORMAL"
                fl = final_level(il, r["level"])
                w.writerow([datetime.now().isoformat(timespec="seconds"), s.get("temperature_c"),
                            s.get("humidity_percent"), s.get("soil_temperature_c"), s.get("soil_moisture"),
                            s.get("light_level"), disease, None if conf is None else round(conf, 1),
                            r["eri"], r["top_disease"], r["level"], il, fl, json.dumps(r["scores"])])
                f.flush()
                json.dump(eri.state(), open(STATE, "w"))
                print(datetime.now().strftime("%H:%M:%S"), "T", s.get("temperature_c"), "RH", s.get("humidity_percent"),
                      "| AI", disease, "->", il, "| ERI", r["eri"], r["top_disease"], "->", r["level"], "| FINAL", fl)
            except Exception as e:
                print("record failed:", type(e).__name__, e)
            n += 1
            if a.count and n >= a.count:
                break
            time.sleep(max(0, minutes * 60 - (time.time() - t0)))


if __name__ == "__main__":
    main()
