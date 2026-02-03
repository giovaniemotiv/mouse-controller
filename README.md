# Mouse Controller & Visualizer

A NeuroGaming application suite that translates head motion into cursor movements using the Emotiv Cortex API. This project includes both a direct OS mouse controller and a WebSocket-based streaming system for web visualization.

## 🚀 Features

-   **Head Tracking**: Translates headset gyroscope/quaternion data into smooth mouse cursor movement.
-   **Mental Commands**: Maps mental commands (e.g., "Push") to mouse clicks.
-   **WebSocket Streaming**: Broadcasts cursor position to a web client for visualization.
-   **Cross-Platform**: Supports Windows, macOS, and Linux.

## 🛠 Prerequisites

-   **Python 3.8+**
-   **Emotiv Headset** (Insight, EPOC+, etc.)
-   **Cortex App** installed and running (for real device connection).
-   **Emotiv Credentials** (Client ID and Client Secret).

## 📦 Installation

It is recommended to use a virtual environment.

### macOS / Linux
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Windows
```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

## 🎮 Usage

### 1. Mouse Transmitter (WebSocket Server)

This is the core component that connects to the headset and streams the calculated cursor position.

**Run with Real Headset (Default):**
Ensure your Cortex App is running and headset is connected.
```bash
python mouse_transmitter.py
```

**Run in Simulation Mode:**
Test the system without a headset (generates simulated movement patterns).
```bash
python mouse_transmitter.py --simulate
```

### 2. Web Visualizer (Client)

A real-time visualizer that displays the cursor movement in your browser.

1.  Start the **Mouse Transmitter** first.
2.  Open the `web_visualizer/index.html` file in your web browser.
    *   **macOS**: `open web_visualizer/index.html`
    *   **Windows**: Double-click the file or `start web_visualizer/index.html`

The blue circle will verify the connection and begin moving based on your head tracking data.

## ⚙️ Configuration

To use a real headset, you must configure your Emotiv credentials.

Open `mouse_controller.py` and update the **USER CONFIGURATION** section:

```python
# mouse_controller.py

USER_CLIENT_ID = "YOUR_CLIENT_ID"
USER_CLIENT_SECRET = "YOUR_CLIENT_SECRET"
USER_ALLOW_MOUSE = True
```

Alternatively, you can pass these as command-line arguments.

## 📁 Project Structure

-   `mouse_transmitter.py`: **(New)** WebSocket server that streams head-tracking coordinates.
-   `web_visualizer/`: **(New)** Web client for visualization.
    -   `index.html`: Entry point.
    -   `script.js`: WebSocket logic.
    -   `style.css`: Visual styling.
-   `mouse_controller.py`: Legacy script for direct OS mouse control.
-   `cortex.py`: Cortex API wrapper.
-   `neurogaming/`: Core logic for signal processing and movement calculation.

## 🔧 Troubleshooting

-   **Address already in use**: If the server fails to start, ensure no other instance is running on port `8765`.
-   **Chrome not found**: The visualizer is a static HTML file; it works in any modern browser (Safari, Firefox, Edge, Chrome).
-   **Dependencies**: Ensure `websockets` is installed (`pip install websockets`).
