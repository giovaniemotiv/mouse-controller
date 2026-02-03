import asyncio
import json
import websockets
import argparse
import threading
import time
from mouse_controller import NeuroGamingClient

# Global state for virtual cursor
# Coordinates strictly for visualization (0,0 is top-left)
# We will initialize them to a default center, e.g., 960, 540
virtual_cursor = {"x": 960, "y": 540}
cursor_lock = threading.Lock()

# Set of connected clients
connected_clients = set()

# Extend NeuroGamingClient to capture movement instead of moving OS mouse
class WebStreamingClient(NeuroGamingClient):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
    def on_new_mot_data(self, *args, **kwargs):
        # reuse the parent logic to interpret quaternions
        # We temporarily hook the internal program logic or just copy enough logic?
        # Re-using the exact logic is best.
        # But parent.on_new_mot_data eventually calls self.os_mouse.move_by(dx, dy)
        # We want to intercept that.
        
        # Strategy: Let the parent do the heavy lifting of parsing 'mot' -> quaternion -> program.receive_motion
        # But we monkey-patch or override the os_mouse.move_by to update our virtual cursor instead.
        super().on_new_mot_data(*args, **kwargs)

class VirtualMouseAdapter:
    def move_by(self, dx, dy):
        with cursor_lock:
            virtual_cursor["x"] += dx
            virtual_cursor["y"] += dy
            # Optional: Clamp to some screen bounds if desired, e.g. 0-1920, 0-1080
            # keeping it unbounded for now or simple clamping
            virtual_cursor["x"] = max(0, min(1920, virtual_cursor["x"]))
            virtual_cursor["y"] = max(0, min(1080, virtual_cursor["y"]))
            
    def click(self, action):
        # We could also transmit clicks later if needed
        print(f"Virtual Click: {action}")

async def handler(websocket):
    """Handle new websocket connections."""
    connected_clients.add(websocket)
    try:
        await websocket.wait_closed()
    finally:
        connected_clients.remove(websocket)

async def broadcast_cursor_position():
    """Continuously broadcast virtual cursor position to all connected clients."""
    print("Starting cursor position broadcast...")
    while True:
        if connected_clients:
            with cursor_lock:
                x = virtual_cursor["x"]
                y = virtual_cursor["y"]
            
            message = json.dumps({"x": x, "y": y})
            websockets.broadcast(connected_clients, message)
            
        await asyncio.sleep(0.016) # ~60Hz

async def start_server():
    async with websockets.serve(handler, "localhost", 8765):
        print("WebSocket server started on ws://localhost:8765")
        await broadcast_cursor_position()

def run_neuro_client(simulate=False):
    # Setup client
    # If simulating, use dummy creds
    # If real, use defaults from mouse_controller.py (which pulls from env/constants)
    
    # We need to pass valid arguments to NeuroGamingClient
    # It expects: client_id, client_secret, allow_mouse, etc.
    
    # We'll use the constants defined in mouse_controller.py by importing them if possible,
    # or just relying on the argparse defaults logic we are bypassing.
    
    # Let's import the default constants from mouse_controller to be safe
    from mouse_controller import USER_CLIENT_ID, USER_CLIENT_SECRET
    
    client_id = USER_CLIENT_ID if USER_CLIENT_ID else "YOUR_CLIENT_ID"
    client_secret = USER_CLIENT_SECRET if USER_CLIENT_SECRET else "YOUR_CLIENT_SECRET"
    
    if simulate:
        print("Starting in SIMULATION mode...")
        client_id = 'SIM'
        client_secret = 'SIM'

    client = WebStreamingClient(
        client_id, 
        client_secret, 
        allow_mouse=True, # We need logic to run, but we swap the adapter 
        fix_indices=False, # Default behavior
        debug=False
    )
    
    # Swap the OS mouse adapter with our virtual one
    client.os_mouse = VirtualMouseAdapter()
    
    if simulate:
        client.simulate()
    else:
        client.start()

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--simulate', action='store_true', help='Run in simulation mode')
    args = p.parse_args()

    # Start the NeuroGaming client in a separate thread
    neuro_thread = threading.Thread(target=run_neuro_client, args=(args.simulate,))
    neuro_thread.daemon = True
    neuro_thread.start()

    # Run asyncio loop for WebSocket
    try:
        asyncio.run(start_server())
    except KeyboardInterrupt:
        print("Stopping...")

if __name__ == "__main__":
    main()
