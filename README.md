# Mouse Controller

A Python application that enables hands-free mouse control using the Emotiv Cortex API. This application translates head motion into cursor movements and mental commands into clicks.

## Setup

1.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

2.  **Configuration**:
    Open `mouse_controller.py` and modify the **USER CONFIGURATION** section at the top:
    ```python
    USER_CLIENT_ID = "YOUR_CLIENT_ID"
    USER_CLIENT_SECRET = "YOUR_CLIENT_SECRET"
    USER_ALLOW_MOUSE = True
    ```

## Usage

Run the controller:
```bash
python mouse_controller.py
```

### Controls
-   **C**: Calibrate headset (hold head still and neutral).
-   **R**: Reset calibration.
-   **+ / -**: Adjust sensitivity.
-   **Esc**: Exit.

## Files
-   `mouse_controller.py`: Main application script.
-   `cortex.py`: Cortex API wrapper.
-   `neurogaming/`: Logic package for signal processing.
