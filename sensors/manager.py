import os
import glob

class SensorManager:

    def __init__(self):
        self.sensors = {
            "DS18B20": "DISCONNECTED",
            "ADS1115": "DISCONNECTED",
            "DHT": "NOT_CONFIGURED",
            "SOIL_MOISTURE": "WAITING_FOR_ADC",
            "LDR": "WAITING_FOR_ADC"
        }

    def scan(self):
        # DS18B20 temperature sensor
        devices = glob.glob("/sys/bus/w1/devices/28-*")
        if devices:
            self.sensors["DS18B20"] = "CONNECTED"
        else:
            self.sensors["DS18B20"] = "DISCONNECTED"

        # ADS1115 I2C ADC
        adc_devices = glob.glob("/sys/bus/i2c/devices/*-0048")
        if adc_devices:
            self.sensors["ADS1115"] = "CONNECTED"
        else:
            self.sensors["ADS1115"] = "DISCONNECTED"

        return self.sensors

    def show_status(self):
        print("\n========== SENSOR STATUS ==========")

        for name, status in self.scan().items():
            print(f"{name:18} : {status}")

        print("===================================")


if __name__ == "__main__":
    manager = SensorManager()
    manager.show_status()
