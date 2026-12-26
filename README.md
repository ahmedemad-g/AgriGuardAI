# AgriGuard AI

An edge early-warning station for wheat diseases, running on a Raspberry Pi 5. It combines **a leaf-image classifier** with **field-weather risk indices** and reports one clear level: `NORMAL`, `WATCH` or `DANGER`.

Diseases covered: yellow rust, brown rust, septoria and powdery mildew (plus a `healthy` class).

## How it works

| Channel | What it uses | Output |
|---|---|---|
| **Image** | A leaf filter checks that the picture contains a plant, then a YOLO classifier (5 classes, ONNX, 224x224) names the leaf state | class + confidence -> NORMAL / WATCH / DANGER |
| **ERI** (Environmental Risk Index) | Air temperature and humidity, one reading every 15 min. Counts consecutive favourable readings inside each disease's infection window | 0-1 per disease; WATCH from 0.5 (the weather channel never raises DANGER) |
| **IERI** (instant index) | The current reading: temperature fit x wetness (from the dew point) x a light factor for the rusts | 0-100 % per disease |

The **final level** is the higher of the image level and the ERI weather level. A picture with no leaf does not change the level.

Temperature limits per disease follow the project poster (Table 3). Some other limits (the mildew humidity band and the septoria window) are assumptions, flagged `verified: false` in `eri_config.json` and `ieri_config.json`.

## Features

- `monitor.py` - records one reading every 15 minutes (air, soil temperature, soil moisture, light, photo + AI) to `logs/eri_log.csv`
- `web.py` + `agriguard_eri.html` - live dashboard (sensors, IERI, ERI, scan, upload, log, PDF report)
- `bot.py` - Telegram bot with the same functions
- `make_report.py` - PDF reports: a full field report and a per-scan report with the picture and the analysis
- `calibrate.py` / `calibration.json` - two-point sensor calibration (the values used are in `calibration.json`)
- `bench.py` - measures capture-to-alert time on the Pi

## Hardware

Raspberry Pi 5, DHT22 (air temperature and humidity), ADS1115 on I2C 0x48 (soil moisture on A0, light on A1), DS18B20 (soil temperature, 1-Wire), a camera read through OpenCV.

## Setup (on the Pi)

```bash
git clone <this repo> AgriGuardAI && cd AgriGuardAI
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

`best.onnx` (the model) must sit in the project folder.

## Run

```bash
python3 test_eri.py                      # unit checks of the ERI engine
python3 monitor.py --simulate --interval 0.1 --count 5   # dry run without hardware
python3 monitor.py                       # real run, one record every 15 min
python3 web.py                           # dashboard server; open agriguard_eri.html and press Connect
BOT_TOKEN=<token from @BotFather> python3 bot.py         # Telegram bot
```

The bot token is read from the `BOT_TOKEN` environment variable. **Never write it in a file or commit it.**

## Model

YOLO26n-cls, trained on 5 classes (yellow rust, brown rust, septoria, mildew, healthy) taken from the WheatDisease v1.0 dataset: 3427 training, 428 validation and 428 test images (4283 in total). Independent test top-1 accuracy **97.43 %**. Dataset source, license (CC BY 4.0) and attribution: see [DATASET.md](DATASET.md). Training notebook: `notebooks/Agriguardai.ipynb`; training outputs: `docs/model/`. The accuracy is the model's result on its test set, not a field measurement.

## Status and limits

- Leaf wetness is **estimated** from humidity and dew point; there is no wetness sensor.
- Soil moisture and soil temperature are recorded but do not enter the risk calculation.
- The leaf filter is a colour check: green objects that are not leaves can pass it.
- The ERI and IERI describe conditions **favourable to infection**, not a confirmed disease.
