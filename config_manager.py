import json
import os

CONFIG_FILE = "config.json"

DEFAULT_CONFIG = {
    # Emotiv Cortex API
    "client_id": "YOUR_CLIENT_ID",
    "client_secret": "YOUR_CLIENT_SECRET",
    "device_id": "",
    "profile_name": "",

    # Mouse Control Settings
    "allow_mouse": True,
    "simulate": False,
    "save_logs": False,
    "fix_indices": False,

    # Motion Processor Settings
    "sensitivity": 0.24,
    "deadzone": 0.001,
    "smoothing_window": 5,

    # Mental Command Mapping
    # format: [{"command": "push", "action": "LeftPress", "threshold": 0.5, "auto_release": 0}, ...]
    "mental_mappings": [
        {"command": "push", "action": "LeftPress", "threshold": 0.5, "auto_release": 0},
        {"command": "lift", "action": "RightPress", "threshold": 0.5, "auto_release": 0},
        {"command": "drop", "action": "LeftRelease", "threshold": 0.3, "auto_release": 0},
        {"command": "pull", "action": "RightRelease", "threshold": 0.3, "auto_release": 0}
    ]
}

class ConfigManager:
    @staticmethod
    def load_config() -> dict:
        if not os.path.exists(CONFIG_FILE):
            ConfigManager.save_config(DEFAULT_CONFIG)
            return DEFAULT_CONFIG.copy()
        
        try:
            with open(CONFIG_FILE, 'r') as f:
                loaded = json.load(f)
                # Merge with defaults to ensure missing keys are populated
                config = DEFAULT_CONFIG.copy()
                config.update(loaded)
                return config
        except Exception as e:
            print(f"Error loading config: {e}. Using defaults.")
            return DEFAULT_CONFIG.copy()

    @staticmethod
    def save_config(config: dict):
        try:
            with open(CONFIG_FILE, 'w') as f:
                json.dump(config, f, indent=4)
        except Exception as e:
            print(f"Error saving config: {e}")
