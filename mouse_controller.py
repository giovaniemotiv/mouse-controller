"""NeuroGaming Cortex example

Connects to Cortex (WebSocket), subscribes to 'mot' and 'com' streams and forwards
motion -> `QuaternionProcessor` -> `OSMouseAdapter.move_by` and mental -> `OSMouseAdapter.click`.

Default is safe: OS mouse actions are disabled unless `--allow-mouse` is passed.
By default the example replicates the original indexing mismatch (w = motion[3], x = motion[4], ...).
Use `--fix-indices` to correct mapping (recommended for real devices).

Run:
  python neurogaming_client.py --simulate
  python neurogaming_client.py --client-id <id> --client-secret <secret> --allow-mouse

"""

import os
import sys
import time
import argparse
import threading
import csv
from datetime import datetime

# Ensure local directory is used for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from cortex import Cortex
from neurogaming.program import ProgramSimulator
from neurogaming.os_mouse import OSMouseAdapter


class CSVLogger:
    def __init__(self, filename="NeuroGamingDataLogs.csv"):
        self.filename = filename
        self.file = None
        self.writer = None
        self.lock = threading.Lock()
        self._open_file()

    def _open_file(self):
        # Delete if exists to match C# behavior (FileMode.Create/Truncate implied by Logic? 
        # C# code says: if (File.Exists) File.Delete; ... FileMode.Append
        # So effective behavior is start fresh each run.
        if os.path.exists(self.filename):
            try:
                os.remove(self.filename)
            except Exception as e:
                print(f"Warning: Could not remove existing log file: {e}")
        
        try:
            self.file = open(self.filename, mode='w', newline='', encoding='utf-8')
            self.writer = csv.writer(self.file)
        except Exception as e:
            print(f"Error opening log file: {e}")

    def log(self, header: list, data: list):
        if not self.writer:
            return
        
        with self.lock:
            try:
                # C# implementation:
                # 1. Prepends "Timestamp" to header (handled by caller or here)
                # 2. Writes header ?? No, C# writes header only once? 
                # Let's check C# implementation:
                # "if (key == motion... || key == mental...) ... ArrayList header = e[key]... header.Insert(0, "Timestamp"); WriteDataToFile(header)"
                # Wait, C# SubscribedOK calls WriteDataToFile with the HEADER. 
                # And OnMotionDataReceived calls WriteDataToFile with DATA.
                # So we should log whatever is passed.
                
                # Check if we need to prepend timestamp to data if it's missing?
                # C# OnMotionDataReceived passes 'motionData' ArrayList.
                # 'motionData' from Cortex C# wrapper seems to contain raw values.
                # We will trust the caller to format data as list.
                
                self.writer.writerow(data)
                self.file.flush()
            except Exception as e:
                print(f"Error writing to log: {e}")

    def close(self):
        if self.file:
            self.file.close()
            self.file = None

class NeuroGamingClient:
    def __init__(self, client_id: str, client_secret: str, allow_mouse: bool = False, fix_indices: bool = False, debug: bool = False, save_logs: bool = False, mental_mappings: dict = None):
        self.c = Cortex(client_id, client_secret, debug_mode=debug)
        self.program = ProgramSimulator(mental_mappings=mental_mappings)
        self.os_mouse = OSMouseAdapter(allow_system_mouse=allow_mouse)
        self.fix_indices = fix_indices
        self.debug = debug
        self.save_logs = save_logs
        self.logger = CSVLogger() if save_logs else None
        self.running = True

        # Bind events
        self.c.bind(create_session_done=self.on_create_session_done)
        self.c.bind(new_mot_data=self.on_new_mot_data)
        self.c.bind(new_com_data=self.on_new_com_data)
        self.c.bind(new_data_labels=self.on_new_data_labels)
        self.c.bind(inform_error=self.on_inform_error)

    def start(self, headset_id: str = '', profile_name: str = ''):
        if headset_id:
            self.c.set_wanted_headset(headset_id)
        if profile_name:
            self.c.set_wanted_profile(profile_name)

        # Open websocket and start flow
        # info: c.open() blocks until connection closed or error
        self.c.open()

    def close(self):
        self.running = False
        # Only close session if we have an allocated session and auth token (not in simulation)
        if hasattr(self.c, 'auth') and self.c.auth and self.c.session_id:
            try:
                self.c.close_session()
            except Exception:
                pass
        time.sleep(1)
        self.c.close()
        if self.logger:
            self.logger.close()

    def on_create_session_done(self, *args, **kwargs):
        # Subscribe to motion and mental command streams
        print("Session created, subscribing to 'mot' and 'com' streams...", flush=True)
        self.c.sub_request(['mot', 'com'])

    def on_new_data_labels(self, *args, **kwargs):
        data = kwargs.get('data', {})
        # C# behavior: write header to log file when subscribed
        # data['labels'] is the list of columns
        # data['streamName'] is the stream type
        stream_name = data.get('streamName')
        labels = data.get('labels')
        
        if stream_name in ['mot', 'com'] and labels:
            # Prepend Timestamp to match C# behavior
            header = ["Timestamp"] + labels
            if self.logger:
                self.logger.log([], header)

    def on_new_mot_data(self, *args, **kwargs):
        data = kwargs.get('data') or {}
        mot = data.get('mot', [])
        timestamp = data.get('time', time.time())
        
        # Log data
        # C# logs: timestamp + elements of mot
        if self.logger:
            log_entry = [timestamp] + mot
            self.logger.log([], log_entry)

        # Heuristic: find a consecutive quartet in `mot` that looks like a quaternion (norm ~= 1)
        w = x = y = z = None
        found_idx = None

        # If we are NOT fixing indices, we strictly replicate C# behavior
        # C# reads motionData[3], [4], [5], [6] blindly.
        if not self.fix_indices:
            if len(mot) >= 7:
                try:
                    w = float(mot[3])
                    x = float(mot[4])
                    y = float(mot[5])
                    z = float(mot[6])
                    found_idx = 3
                except Exception:
                    pass
        else:
            # Smart mode: Find the quaternion wherever it is
            try:
                nums = [float(v) for v in mot]
                for i in range(0, max(0, len(nums) - 3)):
                    qslice = nums[i:i+4]
                    norm = (qslice[0]**2 + qslice[1]**2 + qslice[2]**2 + qslice[3]**2) ** 0.5
                    if abs(norm - 1.0) < 0.1:  # Stricter threshold to avoid false positives (e.g. index shifted by 1)
                        w, x, y, z = qslice
                        found_idx = i
                        break
            except Exception:
                pass
        
        # Fallback only applies if we failed to find anything (or in strict mode if bounds were exceeded)
        if w is None and self.fix_indices:
             # Fallback: use first 4 elements if in fix mode and heuristic failed
             if len(mot) >= 4:
                try:
                    w, x, y, z = float(mot[0]), float(mot[1]), float(mot[2]), float(mot[3])
                    found_idx = 0
                except Exception:
                    w = x = y = z = None

        if w is None:
            if self.debug:
                print('[DEBUG] Unable to detect quaternion in mot array; skipping sample')
            return

        if self.debug:
            print(f"[DEBUG] Detected quaternion at mot[{found_idx}:{found_idx+4}] -> w={w}, x={x}, y={y}, z={z}")

        # Build a motion-like list with quaternion placed at indices 3..6 as ProgramSimulator expects
        motion = [timestamp, 0, 0, w, x, y, z]

        dx, dy = self.program.receive_motion(motion)

        if dx != 0 or dy != 0:
            # print(f"Moving cursor by dx={dx}, dy={dy}")
            self.os_mouse.move_by(dx, dy)

    def on_new_com_data(self, *args, **kwargs):
        data = kwargs.get('data') or {}
        action = data.get('action')
        power = data.get('power', 0.0)
        timestamp = data.get('time', time.time())

        # Log data
        log_entry = [timestamp, action, power]
        if self.logger:
            self.logger.log([], log_entry)

        mental = [timestamp, action, power]
        act, auto_release_time, should_execute = self.program.receive_mental(mental)
        if should_execute:
            print(f"Executing mental action: {act}", flush=True)
            self.os_mouse.click(act, auto_release_time)

    def on_inform_error(self, *args, **kwargs):
        error_data = kwargs.get('error_data')
        print(f"Cortex error: {error_data}", flush=True)

    # Simulation helpers
    def simulate(self):
        """Simulate flow without connecting to real Cortex: auto-calibrate then send a 90deg pitch down quaternion."""
        print("Simulation start (no Cortex connection)")
        # Calibrate processor to identity like C# integration test
        self.program.quaternion_processor.calibrate(1.0, 0.0, 0.0, 0.0)

        # Write dummy headers
        if self.logger:
            self.logger.log([], ["Timestamp", "DummyHeader1", "DummyHeader2"])

        # Sample quaternion: 90° pitch down -> (0.7071, 0.7071, 0, 0)
        mot = [0.7071, 0.7071, 0.0, 0.0]
        if not self.fix_indices:
            motion = [0, 1, 2, 3] + mot
        else:
            motion = [0, 1, 2] + mot

        # Send repeated samples to fill smoothing
        print("Simulating motion...")
        for i in range(8):
            if not self.running: break
            
            # Log simulated data
            if self.logger:
                self.logger.log([], [time.time()] + mot)
            
            dx, dy = self.program.receive_motion(motion)
            print(f"Simulated iteration {i}: dx={dx}, dy={dy}")
            time.sleep(0.05)

        # Simulate mental command
        print("Simulating mental command...")
        mental = [0, 'push', 0.8]
        # Log simulated mental
        if self.logger:
            self.logger.log([], [time.time(), 'push', 0.8])
        
        act, should = self.program.receive_mental(mental)
        print(f"Simulated mental command -> action={act}, should_execute={should}")
        if should:
            self.os_mouse.click(act)

        print("\nSimulation complete. Press Esc to exit.")
        while self.running:
            time.sleep(0.1)


from config_manager import ConfigManager

# Load configuration once at module level (or inside main)
app_config = ConfigManager.load_config()

def main():
    p = argparse.ArgumentParser()
    # Priority: 1. Command Line Arg, 2. Config File, 3. Env Var, 4. Empty
    default_id = app_config.get("client_id") if app_config.get("client_id") else os.environ.get('CORTEX_CLIENT_ID', '')
    default_secret = app_config.get("client_secret") if app_config.get("client_secret") else os.environ.get('CORTEX_CLIENT_SECRET', '')
    
    p.add_argument('--client-id', default=default_id, help='Cortex app client id')
    p.add_argument('--client-secret', default=default_secret, help='Cortex app client secret')
    
    # helper for boolean default
    p.add_argument('--allow-mouse', action='store_true', help='Allow real OS mouse movement')
    p.add_argument('--fix-indices', action='store_true', help='Use corrected mapping for motion indices')
    p.add_argument('--deadzone', type=float, default=app_config.get("deadzone"), help='Override movement deadzone (float)')
    p.add_argument('--smoothing-window', type=int, default=app_config.get("smoothing_window"), help='Override smoothing window (int)')
    p.add_argument('--sensitivity', type=float, default=app_config.get("sensitivity"), help='Override current sensitivity (float)')
    p.add_argument('--simulate', action='store_true', help='Run local simulation instead of connecting to Cortex')
    p.add_argument('--debug', action='store_true', help='Enable debug output from Cortex client')
    p.add_argument('--save-logs', action='store_true', help='Enable CSV logging')

    args = p.parse_args()

    # Determine final allow_mouse state: True if Arg flag set OR Config Variable set
    final_allow_mouse = args.allow_mouse or app_config.get("allow_mouse", False)
    final_save_logs = args.save_logs or app_config.get("save_logs", False)
    final_fix_indices = args.fix_indices or app_config.get("fix_indices", False)
    final_simulate = args.simulate or app_config.get("simulate", False)

    client_id = args.client_id
    client_secret = args.client_secret
    
    # If the user requested simulation mode, avoid requiring a real Cortex client ID/secret
    if final_simulate:
        client = NeuroGamingClient('SIM', 'SIM', allow_mouse=final_allow_mouse, fix_indices=final_fix_indices, debug=args.debug, save_logs=final_save_logs, mental_mappings=app_config.get("mental_mappings"))
    else:
        if not client_id or not client_secret or client_id == "YOUR_CLIENT_ID":
            print("WARNING: Valid Cortex Client ID and Secret are required to connect.", flush=True)
            print("Please configure them in the UI (or config.json).", flush=True)
            # We don't exit here immediately, maybe they want to see the UI or simulate later?
            # Actually, without credentials this will crash. Let's let Cortex raise auth error.
        
        client = NeuroGamingClient(client_id, client_secret, allow_mouse=final_allow_mouse, fix_indices=final_fix_indices, debug=args.debug, save_logs=final_save_logs, mental_mappings=app_config.get("mental_mappings"))

    # Apply overrides to processor settings if provided
    qp = client.program.quaternion_processor
    if args.deadzone is not None:
        qp.movement_deadzone = args.deadzone
        if client.debug:
            print(f"[DEBUG] Overriding movement_deadzone -> {args.deadzone}")
    if args.smoothing_window is not None:
        qp.SmoothingWindow = args.smoothing_window
        # also rebuild buffer
        qp._movement_buffer = __import__('collections').deque(maxlen=args.smoothing_window)
        if client.debug:
            print(f"[DEBUG] Overriding smoothing window -> {args.smoothing_window}")
    if args.sensitivity is not None:
        qp.current_sensitivity = args.sensitivity
        if client.debug:
            print(f"[DEBUG] Overriding current_sensitivity -> {args.sensitivity}")

    # Start client in a separate thread 
    client_thread = threading.Thread(target=lambda: client.simulate() if final_simulate else client.start(headset_id=app_config.get("device_id",""), profile_name=app_config.get("profile_name","")))
    client_thread.daemon = True
    client_thread.start()

    print("=== NeuroGaming Python Client ===")
    print("Controls:")
    print("  C - Calibrate headset (center position)")
    print("  + - Increase sensitivity")
    print("  - - Decrease sensitivity")
    print("  R - Reset calibration")
    print("  H - Show help")
    print("  Esc - Exit application")
    print("=================================")

    # Keyboard handling loop (Windows only)
    try:
        import msvcrt
        while client_thread.is_alive():
            if msvcrt.kbhit():
                key = msvcrt.getch()
                
                # Handle special keys (arrows etc) which might return double codes, skipping logic for simplicity
                # 'b' prefixes for bytes
                
                if key == b'\x1b': # Esc
                    print("Exiting...")
                    client.running = False
                    break
                elif key.lower() == b'c':
                    print("\nCalibration requested...")
                    client.program.start_calibration()
                elif key.lower() == b'r':
                    print("\nResetting calibration...")
                    client.program.quaternion_processor.reset()
                elif key == b'+' or key == b'=':
                    qp.current_sensitivity += 0.05
                    print(f"\nSensitivity increased: {qp.current_sensitivity:.2f}")
                elif key == b'-' or key == b'_':
                    qp.current_sensitivity = max(0.05, qp.current_sensitivity - 0.05)
                    print(f"\nSensitivity decreased: {qp.current_sensitivity:.2f}")
                elif key.lower() == b'h':
                    print("\nControls: C (Calibrate), R (Reset), +/- (Sensitivity), Esc (Exit)")
            
            time.sleep(0.05)
    except ImportError:
        print("Warning: msvcrt not available (not on Windows?). Keyboard controls disabled.")
        # Just join the thread if we can't capture keyboard
        client_thread.join()
    except KeyboardInterrupt:
        print("\nInterrupted by user")
    finally:
        client.close()
        if client_thread.is_alive():
            client_thread.join(timeout=2.0)
        print("Application terminated.")

if __name__ == '__main__':
    main()
