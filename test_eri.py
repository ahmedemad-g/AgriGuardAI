from eri_engine import ERI, image_level, final_level, dew_point, two_point, load
cfg = load("eri_config.json"); e = ERI(cfg)
print("k:", e.k)
# yellow rust: 11 C, RH 95 for 3 h = 12 readings at 15 min
out = [e.update(11, 95) for _ in range(12)]
assert out[0]["eri"] == 0.08 and out[5]["level"] == "WATCH" and out[11]["eri"] == 1.0 and out[11]["top_disease"] == "yellow_rust", out[11]
assert out[11]["level"] == "WATCH"                      # weather never DANGER
assert e.update(11, 70)["scores"]["yellow_rust"] == 0   # dry reading breaks the window
assert e.update(None, 95)["eri"] == 0                    # missing data breaks it too
assert e.update(30, 95)["eri"] == 0                      # too hot
r = ERI(cfg); [r.update(15, 80) for _ in range(24)]      # mildew: humid, not wet
assert r.update(15, 80)["scores"]["mildew"] == 1.0 and r.update(15, 95)["scores"]["mildew"] == 0
assert image_level("healthy", 99, cfg) == "NORMAL" and image_level("yellow_rust", 90, cfg) == "DANGER"
assert image_level("yellow_rust", 70, cfg) == "WATCH" and final_level("WATCH", "DANGER") == "DANGER"
print("dew point T=12 RH=90:", round(dew_point(12, 90), 1))
assert abs(dew_point(12, 90) - 10.4) < 0.2
t = two_point(0.31, 0, 21.2, 22.0); assert abs(0.31 * t["scale"] + t["offset"]) < 1e-3 and abs(21.2 * t["scale"] + t["offset"] - 22) < 1e-3
print("ALL TESTS PASSED")
