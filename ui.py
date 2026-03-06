import sys
import os
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QCheckBox, QGroupBox, QComboBox,
    QDoubleSpinBox, QSpinBox, QMessageBox, QScrollArea, QFrame, QPlainTextEdit,
    QSlider
)
from PyQt6.QtCore import Qt, QTimer, QProcess
from config_manager import ConfigManager

class EmotivConfigApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Emotiv Mouse Controller - Configuration")
        self.resize(600, 800)
        self.config = ConfigManager.load_config()
        self.transmitter_process = None
        
        self.init_ui()
        self.load_settings()

    def init_ui(self):
        # Main widget and scroll area
        main_widget = QWidget()
        main_layout = QVBoxLayout(main_widget)
        
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(main_widget)
        self.setCentralWidget(scroll)

        # --- 1. Credentials ---
        cred_group = QGroupBox("Cortex Credentials")
        cred_layout = QVBoxLayout()
        
        self.client_id_input = QLineEdit()
        self.client_secret_input = QLineEdit()
        self.client_secret_input.setEchoMode(QLineEdit.EchoMode.Password)
        
        cred_layout.addWidget(QLabel("Client ID:"))
        cred_layout.addWidget(self.client_id_input)
        cred_layout.addWidget(QLabel("Client Secret:"))
        cred_layout.addWidget(self.client_secret_input)
        
        self.device_id_input = QLineEdit()
        self.device_id_input.setPlaceholderText("Leave empty to auto-connect to first device")
        cred_layout.addWidget(QLabel("Headset ID (Optional):"))
        cred_layout.addWidget(self.device_id_input)
        
        self.profile_name_input = QLineEdit()
        self.profile_name_input.setPlaceholderText("Leave empty to use active profile")
        cred_layout.addWidget(QLabel("Profile Name (Optional):"))
        cred_layout.addWidget(self.profile_name_input)
        
        cred_group.setLayout(cred_layout)
        main_layout.addWidget(cred_group)

        # --- 2. General Settings ---
        gen_group = QGroupBox("General Settings")
        gen_layout = QVBoxLayout()
        
        self.allow_mouse_cb = QCheckBox("Allow OS Mouse Movement (Moves real cursor)")
        self.simulate_cb = QCheckBox("Simulation Mode (Test without headset)")
        self.save_logs_cb = QCheckBox("Save Data Logs to CSV")
        self.fix_indices_cb = QCheckBox("Fix Quaternion Indices (Recommended)")
        
        gen_layout.addWidget(self.allow_mouse_cb)
        gen_layout.addWidget(self.simulate_cb)
        gen_layout.addWidget(self.save_logs_cb)
        gen_layout.addWidget(self.fix_indices_cb)
        
        gen_group.setLayout(gen_layout)
        main_layout.addWidget(gen_group)

        # --- 3. Motion Settings ---
        motion_group = QGroupBox("Motion Settings")
        motion_layout = QVBoxLayout()
        
        # Helper to create a slider with a value label
        def create_slider(min_val, max_val, step, get_text_func):
            layout = QHBoxLayout()
            slider = QSlider(Qt.Orientation.Horizontal)
            slider.setMinimum(min_val)
            slider.setMaximum(max_val)
            slider.setSingleStep(step)
            
            val_label = QLabel()
            val_label.setFixedWidth(50)
            
            def update_label(val):
                val_label.setText(get_text_func(val))
            
            slider.valueChanged.connect(update_label)
            return layout, slider, val_label, update_label
            
        # Sensitivity (0.01 to 5.0 -> 1 to 500)
        sens_layout, self.sens_slider, self.sens_label, self.update_sens_lbl = create_slider(1, 500, 1, lambda x: f"{x/100:.2f}")
        sens_layout.addWidget(QLabel("Sensitivity:"))
        sens_layout.addWidget(self.sens_slider)
        sens_layout.addWidget(self.sens_label)
        motion_layout.addLayout(sens_layout)
        
        # Deadzone (0.0 to 0.5 -> 0 to 500, scaling by 1000)
        dead_layout, self.dead_slider, self.dead_label, self.update_dead_lbl = create_slider(0, 500, 1, lambda x: f"{x/1000:.3f}")
        dead_layout.addWidget(QLabel("Deadzone:"))
        dead_layout.addWidget(self.dead_slider)
        dead_layout.addWidget(self.dead_label)
        motion_layout.addLayout(dead_layout)
        
        # Smoothing Window (1 to 20 -> 1 to 20)
        smooth_layout, self.smooth_slider, self.smooth_label, self.update_smooth_lbl = create_slider(1, 20, 1, lambda x: str(x))
        smooth_layout.addWidget(QLabel("Smoothing Window (Frames):"))
        smooth_layout.addWidget(self.smooth_slider)
        smooth_layout.addWidget(self.smooth_label)
        motion_layout.addLayout(smooth_layout)
        
        motion_group.setLayout(motion_layout)
        main_layout.addWidget(motion_group)

        # --- 4. Mental Commands ---
        mental_group = QGroupBox("Mental Commands Mapping")
        self.mental_layout = QVBoxLayout()
        self.mapping_rows = [] 
        
        AVAILABLE_COMMANDS = ["None", "push", "pull", "lift", "drop", "click", "left", "right"]
        AVAILABLE_ACTIONS = ["None", "LeftPress", "LeftRelease", "RightPress", "RightRelease", "LeftAutoRelease"]
        
        for i in range(4):
            row = QHBoxLayout()
            
            cmd_combo = QComboBox()
            cmd_combo.addItems(AVAILABLE_COMMANDS)
            row.addWidget(QLabel("Cmd:"))
            row.addWidget(cmd_combo)
            
            action_combo = QComboBox()
            action_combo.addItems(AVAILABLE_ACTIONS)
            row.addWidget(QLabel("Action:"))
            row.addWidget(action_combo)
            
            # Threshold Slider (0.0 to 1.0 -> 0 to 100)
            thresh_slider = QSlider(Qt.Orientation.Horizontal)
            thresh_slider.setMinimum(0)
            thresh_slider.setMaximum(100)
            thresh_label = QLabel("0.50")
            thresh_label.setFixedWidth(35)
            thresh_slider.valueChanged.connect(lambda val, lbl=thresh_label: lbl.setText(f"{val/100:.2f}"))
            row.addWidget(QLabel("Thresh:"))
            row.addWidget(thresh_slider)
            row.addWidget(thresh_label)
            
            # Time Slider (0 to 10s)
            time_slider = QSlider(Qt.Orientation.Horizontal)
            time_slider.setMinimum(0)
            time_slider.setMaximum(10)
            time_label = QLabel("0s")
            time_label.setFixedWidth(25)
            time_slider.valueChanged.connect(lambda val, lbl=time_label: lbl.setText(f"{val}s"))
            time_title_lbl = QLabel("Time:")
            row.addWidget(time_title_lbl)
            row.addWidget(time_slider)
            row.addWidget(time_label)
            
            def toggle_time_widgets(action_text, title=time_title_lbl, slider=time_slider, val=time_label):
                is_auto_release = (action_text == "LeftAutoRelease")
                title.setVisible(is_auto_release)
                slider.setVisible(is_auto_release)
                val.setVisible(is_auto_release)
                
            action_combo.currentTextChanged.connect(toggle_time_widgets)
            toggle_time_widgets(action_combo.currentText())
            
            self.mapping_rows.append({
                "command": cmd_combo,
                "action": action_combo,
                "threshold_slider": thresh_slider,
                "time_slider": time_slider
            })
            self.mental_layout.addLayout(row)
            
        mental_group.setLayout(self.mental_layout)
        main_layout.addWidget(mental_group)

        # --- Actions ---
        action_layout = QHBoxLayout()
        
        self.save_btn = QPushButton("Save Configuration")
        self.save_btn.clicked.connect(self.save_settings)
        action_layout.addWidget(self.save_btn)
        
        self.start_btn = QPushButton("Start Web Transmitter")
        self.start_btn.setStyleSheet("background-color: #28a745; color: white; font-weight: bold;")
        self.start_btn.clicked.connect(self.toggle_transmitter)
        action_layout.addWidget(self.start_btn)
        
        main_layout.addLayout(action_layout)
        
        # --- Terminal Output ---
        term_group = QGroupBox("Live Terminal Output")
        term_layout = QVBoxLayout()
        self.terminal_output = QPlainTextEdit()
        self.terminal_output.setReadOnly(True)
        self.terminal_output.setStyleSheet("background-color: #1e1e1e; color: #00ff00; font-family: monospace; min-height: 200px;")
        term_layout.addWidget(self.terminal_output)
        term_group.setLayout(term_layout)
        main_layout.addWidget(term_group)

        # Status Label
        self.status_label = QLabel("Status: Idle")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(self.status_label)

    def load_settings(self):
        self.client_id_input.setText(self.config.get("client_id", ""))
        self.client_secret_input.setText(self.config.get("client_secret", ""))
        self.device_id_input.setText(self.config.get("device_id", ""))
        self.profile_name_input.setText(self.config.get("profile_name", ""))
        
        self.allow_mouse_cb.setChecked(self.config.get("allow_mouse", False))
        self.simulate_cb.setChecked(self.config.get("simulate", False))
        self.save_logs_cb.setChecked(self.config.get("save_logs", False))
        self.fix_indices_cb.setChecked(self.config.get("fix_indices", False))
        
        # Load Motion Sliders
        sens_val = self.config.get("sensitivity", 0.24)
        self.sens_slider.setValue(int(sens_val * 100))
        self.update_sens_lbl(int(sens_val * 100))
        
        dead_val = self.config.get("deadzone", 0.001)
        self.dead_slider.setValue(int(dead_val * 1000))
        self.update_dead_lbl(int(dead_val * 1000))
        
        smooth_val = self.config.get("smoothing_window", 5)
        self.smooth_slider.setValue(int(smooth_val))
        self.update_smooth_lbl(int(smooth_val))
        
        mappings = self.config.get("mental_mappings", [])
        if isinstance(mappings, dict):
            # Legacy conversion
            mappings = [{"command": k, "action": v.get("action","None"), "threshold": v.get("threshold", 0.5), "auto_release": 0} for k, v in mappings.items()][:4]
        
        def set_combo(combo, val):
            idx = combo.findText(str(val))
            if idx >= 0:
                combo.setCurrentIndex(idx)
                
        for i, row_data in enumerate(mappings):
            if i >= 4:
                break
            widgets = self.mapping_rows[i]
            set_combo(widgets["command"], row_data.get("command", "None"))
            set_combo(widgets["action"], row_data.get("action", "None"))
            t_val = int(row_data.get("threshold", 0.5) * 100)
            widgets["threshold_slider"].setValue(t_val) # triggers label update
            widgets["time_slider"].setValue(int(row_data.get("auto_release", 0)))

    def save_settings(self):
        self.config["client_id"] = self.client_id_input.text()
        self.config["client_secret"] = self.client_secret_input.text()
        self.config["device_id"] = self.device_id_input.text()
        self.config["profile_name"] = self.profile_name_input.text()
        
        self.config["allow_mouse"] = self.allow_mouse_cb.isChecked()
        self.config["simulate"] = self.simulate_cb.isChecked()
        self.config["save_logs"] = self.save_logs_cb.isChecked()
        self.config["fix_indices"] = self.fix_indices_cb.isChecked()
        
        self.config["sensitivity"] = self.sens_slider.value() / 100.0
        self.config["deadzone"] = self.dead_slider.value() / 1000.0
        self.config["smoothing_window"] = self.smooth_slider.value()
        
        mappings = []
        for widgets in self.mapping_rows:
            cmd = widgets["command"].currentText()
            if cmd != "None":
                mappings.append({
                    "command": cmd,
                    "action": widgets["action"].currentText(),
                    "threshold": widgets["threshold_slider"].value() / 100.0,
                    "auto_release": float(widgets["time_slider"].value())
                })
        self.config["mental_mappings"] = mappings
        
        ConfigManager.save_config(self.config)
        QMessageBox.information(self, "Success", "Configuration saved to config.json")

    def toggle_transmitter(self):
        if self.transmitter_process is None:
            self.save_settings()
            
            script_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mouse_transmitter.py")
            python_exe = sys.executable
            
            try:
                self.terminal_output.clear()
                self.terminal_output.appendPlainText("--- Starting Web Transmitter ---")
                
                self.transmitter_process = QProcess()
                self.transmitter_process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
                self.transmitter_process.readyReadStandardOutput.connect(self.handle_stdout)
                self.transmitter_process.finished.connect(self.process_finished)
                
                # Use python executable directly with -u for unbuffered stdout
                self.transmitter_process.start(python_exe, ["-u", script_path])
                
                self.start_btn.setText("Stop Web Transmitter")
                self.start_btn.setStyleSheet("background-color: #dc3545; color: white; font-weight: bold;")
                self.status_label.setText("Status: Server Running!")
            except Exception as e:
                QMessageBox.critical(self, "Execution Error", f"Failed to start transmitter: {e}")
        else:
            self.stop_transmitter()

    def handle_stdout(self):
        if self.transmitter_process:
            data = self.transmitter_process.readAllStandardOutput()
            stdout = bytes(data).decode("utf8")
            self.terminal_output.moveCursor(self.terminal_output.textCursor().MoveOperation.End)
            self.terminal_output.insertPlainText(stdout)
            self.terminal_output.moveCursor(self.terminal_output.textCursor().MoveOperation.End)

    def process_finished(self):
        if self.transmitter_process:
            self.transmitter_process = None
        self.start_btn.setText("Start Web Transmitter")
        self.start_btn.setStyleSheet("background-color: #28a745; color: white; font-weight: bold;")
        self.status_label.setText("Status: Stopped")
        self.terminal_output.appendPlainText("--- Process Exited ---")

    def stop_transmitter(self):
        if self.transmitter_process:
            self.transmitter_process.terminate()
            if not self.transmitter_process.waitForFinished(2000):
                self.transmitter_process.kill()
            self.transmitter_process = None
            
        self.start_btn.setText("Start Web Transmitter")
        self.start_btn.setStyleSheet("background-color: #28a745; color: white; font-weight: bold;")
        self.status_label.setText("Status: Stopped")

    def closeEvent(self, event):
        self.stop_transmitter()
        event.accept()

def main():
    app = QApplication(sys.argv)
    
    # Try to set a modern style
    app.setStyle("Fusion")
    
    window = EmotivConfigApp()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
