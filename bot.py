import os, io, time, contextlib, cv2, requests
exec(open("run.py").read().replace("\nmain()", ""))
from agriguard import run_agriguard
from eri_view import text as report, with_final, extras

TOKEN = os.environ["BOT_TOKEN"]
API = "https://api.telegram.org/bot" + TOKEN
IMG = "test_images/scan.jpg"
KEYS = {"keyboard": [["Full Scan", "Photo"], ["Sensors", "Log"], ["Report"]], "resize_keyboard": True}
owner, last = None, 0

def send(text):
    requests.post(API + "/sendMessage", json={"chat_id": owner, "text": text[:4000], "reply_markup": KEYS}, timeout=30)

def send_file(method, field, path):
    with open(path, "rb") as f:
        requests.post(API + "/" + method, data={"chat_id": owner}, files={field: f}, timeout=60)

def capture():
    c = cv2.VideoCapture(0)
    [c.read() for i in range(10)]
    ok, frame = c.read()
    c.release()
    return ok and cv2.imwrite(IMG, frame)

def sensors():
    m = SensorDataManager()
    data = m.get_data()
    m.save()
    return data

def analyze():
    data = sensors()
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        run_agriguard(data)
    final_text = with_final(out.getvalue(), extras(data))
    send(f"{report(data)}\n{final_text}")
    try:
        from make_report import build
        send_file("sendDocument", "document", build(None, "logs/scan_report.pdf", scan_mode=True))
    except ImportError:
        send("The scan report needs reportlab: .venv/bin/pip install reportlab")
    except Exception as e:
        send("Scan report failed: " + str(e))

def handle(msg):
    text = msg.get("text")
    doc = msg.get("document", {})
    file_id = msg["photo"][-1]["file_id"] if "photo" in msg else None
    if doc.get("mime_type", "").startswith("image/"):
        file_id = doc["file_id"]
    if file_id:
        info = requests.get(API + "/getFile", params={"file_id": file_id}, timeout=30).json()
        url = "https://api.telegram.org/file/bot" + TOKEN + "/" + info["result"]["file_path"]
        with open(IMG, "wb") as f:
            f.write(requests.get(url, timeout=60).content)
        analyze()
    elif text in ("Full Scan", "Photo"):
        if not capture():
            send("Camera error")
            return
        send_file("sendPhoto", "photo", IMG)
        if text == "Full Scan":
            analyze()
    elif text == "Sensors":
        send(report(sensors()))
    elif text == "Report":
        send("Preparing the report, about 10 seconds...")
        try:
            from make_report import build
            data = extras(sensors())
            send_file("sendDocument", "document", build(data))
        except ImportError:
            send("The report needs reportlab: .venv/bin/pip install reportlab")
        except Exception as e:
            send("Report failed: " + str(e))
    elif text == "Log":
        sensors()
        send_file("sendDocument", "document", "logs/sensor_log.csv")
    else:
        send("Choose a button, or send me an image")

print("Bot is running...")
while True:
    try:
        r = requests.get(API + "/getUpdates", params={"offset": last + 1, "timeout": 30}, timeout=40).json()
        for u in r["result"]:
            last = u["update_id"]
            msg = u.get("message")
            if not msg:
                continue
            owner = owner or msg["chat"]["id"]
            if msg["chat"]["id"] == owner:
                handle(msg)
    except Exception as e:
        print("Error:", type(e).__name__)
        time.sleep(5)
