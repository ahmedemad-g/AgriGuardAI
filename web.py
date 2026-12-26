import io, json, base64, contextlib, cv2
from http.server import BaseHTTPRequestHandler, HTTPServer
exec(open("run.py").read().replace("\nmain()", ""))
from agriguard import run_agriguard
from eri_view import extras, with_final
IMG = "test_images/scan.jpg"

def sensors():
    m = SensorDataManager()
    data = m.get_data()
    m.save()
    return data

def capture():
    c = cv2.VideoCapture(0)
    [c.read() for i in range(10)]
    ok, frame = c.read()
    c.release()
    if not (ok and cv2.imwrite(IMG, frame)):
        raise RuntimeError("camera")

def image():
    with open(IMG, "rb") as f:
        return base64.b64encode(f.read()).decode()

def analyze():
    data, out = sensors(), io.StringIO()
    with contextlib.redirect_stdout(out):
        run_agriguard(data)
    ex = extras(data)
    return {"sensors": ex, "result": with_final(out.getvalue(), ex), "image": image()}

class Handler(BaseHTTPRequestHandler):
    def reply(self, body, kind="application/json", code=200):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def run(self, job):
        try:
            self.reply(json.dumps(job()).encode())
        except Exception as e:
            self.reply(json.dumps({"error": str(e)}).encode(), code=500)

    def do_GET(self):
        if self.path == "/sensors":
            self.run(lambda: {"sensors": extras(sensors())})
        elif self.path == "/photo":
            self.run(lambda: (capture(), {"image": image()})[1])
        elif self.path == "/scan":
            self.run(lambda: (capture(), analyze())[1])
        elif self.path == "/report":
            try:
                from make_report import build
                path = build(extras(sensors()))
                with open(path, "rb") as f:
                    self.reply(f.read(), "application/pdf")
            except ImportError:
                self.reply(json.dumps({"error": "reportlab is not installed on the Pi"}).encode(), code=500)
            except Exception as e:
                self.reply(json.dumps({"error": "report failed: " + str(e)}).encode(), code=500)
        elif self.path == "/scan_report":
            try:
                from make_report import build
                with open(build(None, "logs/scan_report.pdf", scan_mode=True), "rb") as f:
                    self.reply(f.read(), "application/pdf")
            except ImportError:
                self.reply(json.dumps({"error": "reportlab is not installed on the Pi"}).encode(), code=500)
            except Exception as e:
                self.reply(json.dumps({"error": "report failed: " + str(e)}).encode(), code=500)
        elif self.path == "/log":
            sensors()
            with open("logs/sensor_log.csv", "rb") as f:
                self.reply(f.read(), "text/csv")
        else:
            self.reply(b"{}", code=404)

    def do_POST(self):
        def job():
            with open(IMG, "wb") as f:
                f.write(self.rfile.read(int(self.headers["Content-Length"])))
            return analyze()
        self.run(job)

print("Web server on port 8000")
HTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
