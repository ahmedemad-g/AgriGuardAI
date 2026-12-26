"""Two-point calibration helper.
  python3 calibrate.py temperature_c RAW1 REF1 RAW2 REF2
Example: ice bath reads 0.31, reference 0.0; room reads 21.2, reference 22.0
  python3 calibrate.py soil_temperature_c 0.31 0 21.2 22.0
Then it updates calibration.json."""
import sys, json
from eri_engine import two_point
name, *v = sys.argv[1:]
r = two_point(*map(float, v))
with open("calibration.json") as f:
    c = json.load(f)
c[name] = r
with open("calibration.json", "w") as f:
    json.dump(c, f, indent=2)
print(name, r)
