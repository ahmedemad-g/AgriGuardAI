from sensors.manager import SensorManager
from sensors.data_manager import SensorDataManager
from agriguard import run_agriguard

def main():
    print("\n========== AGRIGUARD SYSTEM ==========")

    sensor_manager = SensorManager()
    sensor_manager.show_status()

    data_manager = SensorDataManager()
    sensor_data = data_manager.get_data()
    data_manager.save()

    print("\n========== SENSOR DATA ==========")
    print(sensor_data)
    print("SENSOR DATA MANAGER: READY")

    print("\n========== AI MODULE ==========")
    run_agriguard(sensor_data)

    print("\n========== SYSTEM STATUS ==========")
    print("AI MODULE: READY")
    print("DECISION ENGINE: READY")
    print("SENSOR MANAGER: READY")
    print("DATA MANAGER: READY")
    print("CAMERA: DEFERRED")
    print("=====================================")

if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("SYSTEM ERROR:", error)
