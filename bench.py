"""Measures the capture-to-alert time on the Pi (requirement: 5 s or less).
Run in ~/AgriGuardAI with the monitor and web/bot STOPPED:  .venv/bin/python bench.py
Each run = read sensors + take photo + AI model + ERI + final level. Prints the times in seconds."""
import sys, time
from eri_engine import ERI, load, calibrate, final_level, image_level
from monitor import hardware, simulated

N = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 5
read, photo = simulated() if "--simulate" in sys.argv else hardware()
cfg, cal = load("eri_config.json"), load("calibration.json")
eri, totals = ERI(cfg), []
print("run  sensors  photo+AI   ERI   TOTAL")
for i in range(N + 1):                       # run 0 = warm-up, not counted
    t0 = time.perf_counter()
    s = calibrate(read(), cal)
    t1 = time.perf_counter()
    disease, conf = photo()
    t2 = time.perf_counter()
    r = eri.update(s.get("temperature_c"), s.get("humidity_percent"))
    final_level(image_level(disease, conf, cfg), r["level"])
    t3 = time.perf_counter()
    if i:
        totals.append(t3 - t0)
    print(f"{'warm' if not i else i:>4}  {t1 - t0:6.2f}  {t2 - t1:8.2f}  {t3 - t2:5.3f}  {t3 - t0:6.2f}")
print(f"\nmean {sum(totals) / len(totals):.2f} s, worst {max(totals):.2f} s -> "
      + ("meets the 5 s requirement" if max(totals) <= 5 else "ABOVE 5 s"))
