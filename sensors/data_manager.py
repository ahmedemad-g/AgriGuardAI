from datetime import datetime
import csv
import os

class SensorDataManager:

    def __init__(self):
        self.data = {
            "temperature_c": None,
            "humidity_percent": None,
            "soil_moisture": None,
            "light_level": None
        }
        self.log_file = "logs/sensor_log.csv"

    def update(self, sensor_name, value):
        if sensor_name not in self.data:
            raise ValueError(f"Unknown sensor: {sensor_name}")

        self.data[sensor_name] = value

    def get_data(self):
        return self.data.copy()

    def save(self):
        os.makedirs("logs", exist_ok=True)
        exists = os.path.exists(self.log_file)

        with open(self.log_file, "a", newline="") as file:
            writer = csv.writer(file)

            if not exists:
                writer.writerow([
                    "timestamp",
                    "temperature_c",
                    "humidity_percent",
                    "soil_moisture",
                    "light_level"
                ])

            writer.writerow([
                datetime.now().isoformat(timespec="seconds"),
                self.data["temperature_c"],
                self.data["humidity_percent"],
                self.data["soil_moisture"],
                self.data["light_level"]
            ])

if __name__ == "__main__":
    manager = SensorDataManager()
    print("SENSOR DATA INTERFACE READY")
    print(manager.get_data())
