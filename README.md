# Mouse Controller

A Python application that enables hands-free mouse control using the Emotiv Cortex API. This application translates head motion into cursor movements and mental commands into clicks.

## Platform Support

-   **Windows**: Full support (Mouse control + Keyboard hotkeys).
-   **macOS / Linux**: Support for Mouse control. (Keyboard hotkeys like 'Calibration' are currently Windows-only).

## Prerequisites

-   Python 3.8 or higher.
-   An Emotiv Headset and Cortex App credentials.

## Setup

### 1. Install Dependencies

It is recommended to use a virtual environment.

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

**macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configuration

Open `mouse_controller.py` and modify the **USER CONFIGURATION** section at the top to valid credentials:

```python
# mouse_controller.py

USER_CLIENT_ID = "YOUR_CLIENT_ID"
USER_CLIENT_SECRET = "YOUR_CLIENT_SECRET"
USER_ALLOW_MOUSE = True
```

Alternatively, you can pass these as arguments when running the script.

## Running the Application

### Windows

Run the script directly with Python:

```bash
python mouse_controller.py
```

To run in simulation mode (no headset required):
```bash
python mouse_controller.py --simulate
```

### macOS / Linux

You can use the provided helper script:

```bash
./run.sh
```

Or run directly with Python:

```bash
python3 mouse_controller.py
```

## Controls

> **Note:** Keyboard controls currently require the active terminal window on Windows.

-   **C**: Calibrate headset (hold head still and neutral).
-   **R**: Reset calibration.
-   **+ / -**: Adjust sensitivity.
-   **Esc**: Exit application.

## Troubleshooting

-   **Dependency Errors**: Ensure you are running `pip install` in an environment where your Python version matches the project requirements. The `requirements.txt` is configured to handle OS-specific dependencies automatically.
-   **Connection Issues**: Ensure the Emotiv App is open and the headset is connected.
-   **Keyboard Controls**: If running on Linux/macOS, keyboard hotkeys are disabled. You must stop the program using `Ctrl+C` in the terminal.

## Files structure

-   `mouse_controller.py`: Main application script.
-   `cortex.py`: Cortex API wrapper.
-   `neurogaming/`: Logic package for signal processing and mouse control.
