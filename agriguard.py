import os
import cv2
import csv
import numpy as np
import onnxruntime as ort
from leaf_filter import check_leaf
from datetime import datetime
from modules.decision_engine import DecisionEngine

MODEL_PATH = "best.onnx"
IMAGE_SIZE = 224
IMAGE_DIR = "test_images"
LOG_FILE = "logs/agriguard_log.csv"

CLASSES = [
    "brown_rust",
    "healthy",
    "mildew",
    "septoria",
    "yellow_rust"
]

decision_engine = DecisionEngine()
LAST = {}  # scores of the last classified image, read by the PDF report

print("Loading AgriGuard AI...")
session = ort.InferenceSession(
    MODEL_PATH,
    providers=["CPUExecutionProvider"]
)
input_name = session.get_inputs()[0].name
output_name = session.get_outputs()[0].name
print("MODEL LOADED SUCCESSFULLY")


def classify_image(image_path):
    image = cv2.imread(image_path)
    if image is None:
        raise ValueError("Cannot read image")

    is_leaf, reason = check_leaf(image)
    if not is_leaf:
        print("NO LEAF:", reason)
        LAST["scores"] = None
        return "no_leaf", 0.0

    image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    image = cv2.resize(image, (IMAGE_SIZE, IMAGE_SIZE))
    image = image.astype(np.float32) / 255.0
    image = np.transpose(image, (2, 0, 1))
    image = np.expand_dims(image, axis=0)

    output = session.run(
        [output_name],
        {input_name: image}
    )[0]

    scores = output[0].astype(np.float64)

    if np.any(scores < 0) or not np.isclose(scores.sum(), 1.0, atol=0.01):
        scores = np.exp(scores - np.max(scores))
        scores /= scores.sum()

    LAST["scores"] = {c: round(float(s) * 100, 2) for c, s in zip(CLASSES, scores)}
    class_id = int(np.argmax(scores))
    confidence = float(scores[class_id]) * 100
    return CLASSES[class_id], confidence


def save_result(image_path, result):
    os.makedirs("logs", exist_ok=True)
    file_exists = os.path.exists(LOG_FILE)

    with open(LOG_FILE, "a", newline="") as file:
        writer = csv.writer(file)

        if not file_exists:
            writer.writerow([
                "timestamp", "image", "classification",
                "confidence", "status", "sensor_status", "alerts"
            ])

        writer.writerow([
            datetime.now().isoformat(timespec="seconds"),
            image_path,
            result["detected_disease"],
            result["confidence"],
            result["plant_status"],
            result["sensor_status"],
            "; ".join(result["alerts"])
        ])


def run_agriguard(sensor_data=None):
    print("\n========== AGRIGUARD AI ==========")

    if not os.path.isdir(IMAGE_DIR):
        print("No test_images folder found.")
        return

    image_files = []
    for root, _, files in os.walk(IMAGE_DIR):
        for filename in files:
            if filename.lower().endswith((".jpg", ".jpeg", ".png", ".bmp")):
                image_files.append(os.path.join(root, filename))

    if not image_files:
        print("No images found. Add images to test_images.")
        return

    for image_path in sorted(image_files):
        try:
            disease, confidence = classify_image(image_path)
            result = decision_engine.evaluate(disease, confidence, sensor_data)

            print("\nIMAGE:", image_path)
            print("CLASSIFICATION:", disease.upper())
            print(f"CONFIDENCE: {confidence:.2f}%")
            print("PLANT STATUS:", result["plant_status"])

            for alert in result["alerts"]:
                print("ALERT:", alert)

            save_result(image_path, result)

        except Exception as error:
            print("IMAGE ERROR:", image_path, error)

    print("\nResults saved to:", LOG_FILE)
    print("==================================")


if __name__ == "__main__":
    try:
        run_agriguard()
    except Exception as error:
        print("AGRIGUARD ERROR:", error)
