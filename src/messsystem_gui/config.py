import json
from pathlib import Path

DEFAULT_CONFIG ={
    "Baudrate": 115200,
    "MeasurementCount": 0,
    "EnableMeasurement": True,
}

def load_config(filename: str) -> dict:
    config = dict(DEFAULT_CONFIG)
    path = Path(filename)
    if path.exists():
        try:
            with path.open('r', encoding='utf-8') as f:
                config.update(json.load(f)) 
        except json.JSONDecodeError:
            print(f"Warnung: {filename} ist fehlerhaft, verwende Standardwerte.")

    return config
             