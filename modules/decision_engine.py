class DecisionEngine:

    REQUIRED_SENSORS = [
        "temperature_c",
        "humidity_percent",
        "soil_moisture",
        "light_level"
    ]

    def evaluate(self, disease=None, confidence=None,
                 sensor_data=None, critical_flags=None):

        sensor_data = sensor_data or {}
        critical_flags = critical_flags or []

        readings = {
            name: sensor_data.get(name)
            for name in self.REQUIRED_SENSORS
        }

        available = {
            name: value
            for name, value in readings.items()
            if isinstance(value, (int, float))
        }

        missing = [
            name for name, value in readings.items()
            if value is None
        ]

        result = {
            "plant_status": "UNKNOWN",
            "detected_disease": disease or "NOT_AVAILABLE",
            "confidence": confidence,
            "sensor_status": (
                "AVAILABLE" if available else "DISCONNECTED"
            ),
            "sensor_readings": readings,
            "missing_sensors": missing,
            "alerts": []
        }

        if critical_flags:
            result["plant_status"] = "CRITICAL"
            result["alerts"].extend(critical_flags)
            return result

        if disease is None or confidence is None:
            result["alerts"].append(
                "AI result unavailable"
            )
            return result

        if disease == "no_leaf":
            result["alerts"].append(
                "No wheat leaf in the image - point the camera at a leaf in good light"
            )
            return result

        if confidence < 60:
            result["alerts"].append(
                "AI confidence is too low"
            )
            return result

        if disease != "healthy":
            result["plant_status"] = "WARNING"
            result["alerts"].append(
                f"Possible disease detected: {disease}"
            )
            return result

        if missing:
            result["alerts"].append(
                "Waiting for complete sensor readings"
            )
            return result

        result["plant_status"] = "NORMAL"
        result["alerts"].append(
            "No disease detected and required sensor readings available"
        )

        return result
