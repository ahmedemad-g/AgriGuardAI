import os, fcntl, time, glob
from sensors.data_manager import SensorDataManager
from main import main

def volts(ch):
    fd = os.open("/dev/i2c-1", os.O_RDWR)
    fcntl.ioctl(fd, 0x0703, 0x48)
    os.write(fd, bytes([1, 0xC3 + (ch << 4), 0x83]))
    time.sleep(0.02)
    os.write(fd, bytes([0]))
    v = int.from_bytes(os.read(fd, 2), "big", signed=True) * 4.096 / 32768
    os.close(fd)
    return v

def iio(name):
    for i in range(5):
        try:
            return int(open(glob.glob("/sys/bus/iio/devices/*/" + name)[0]).read()) / 1000
        except Exception:
            time.sleep(2)

def percent(x):
    return round(max(0, min(100, x * 100)), 1)

old_get = SensorDataManager.get_data

def get_data(self):
    self.update("temperature_c", iio("in_temp_input"))
    self.update("humidity_percent", iio("in_humidityrelative_input"))
    self.update("soil_moisture", percent((3.28 - volts(0)) / (3.28 - 1.30)))
    self.update("light_level", percent((3.3 - volts(1)) / 3.3))
    return old_get(self)

SensorDataManager.get_data = get_data
main()
