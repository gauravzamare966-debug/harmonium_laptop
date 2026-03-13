import tkinter as tk
import time
import threading

from sound_engine import SoundEngine
from key_mapper import get_note_from_key, get_frequency
from pitch_controller import PitchController
from camera_control import CameraController

# UI Constants
WINDOW_WIDTH = 800
WINDOW_HEIGHT = 400

class HarmoniumApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Digital Laptop Harmonium")
        self.root.geometry(f"{WINDOW_WIDTH}x{450}") # Increased height slightly
        self.root.configure(bg="#2E2E2E")
        
        self.sound_engine = SoundEngine()
        self.pitch_controller = PitchController(WINDOW_WIDTH)
        # Passing two callbacks: one for air pressure, one for hand status
        self.camera_controller = CameraController(self.update_air_pressure, self.update_hand_status)
        
        self.current_octave_shift = 0
        self.current_volume = 0.5
        self.camera_air_pressure = 1.0 # Default 1.0 when camera off
        self.is_hand_detected = False
        self.held_keys = set()
        
        self.setup_ui()
        self.bind_events()
        
        # Start demo in a background thread
        threading.Thread(target=self.run_demo, daemon=True).start()

    def setup_ui(self):
        # Header
        header = tk.Label(self.root, text="Laptop Keyboard Harmonium", font=("Helvetica", 24, "bold"), fg="#FFD700", bg="#2E2E2E")
        header.pack(pady=10)
        
        # Status Frame
        status_frame = tk.Frame(self.root, bg="#2E2E2E")
        status_frame.pack(fill=tk.X, padx=20, pady=10)
        
        self.octave_label = tk.Label(status_frame, text=f"Octave: Base", font=("Helvetica", 14), fg="white", bg="#2E2E2E")
        self.octave_label.pack(side=tk.LEFT, padx=10)
        
        self.volume_label = tk.Label(status_frame, text=f"Master Vol: {int(self.current_volume*100)}%", font=("Helvetica", 14), fg="white", bg="#2E2E2E")
        self.volume_label.pack(side=tk.LEFT, padx=10)

        # Air Pump Info
        self.air_pressure_label = tk.Label(status_frame, text="Air Pressure: 100%", font=("Helvetica", 14, "bold"), fg="#00FFFF", bg="#2E2E2E")
        self.air_pressure_label.pack(side=tk.LEFT, padx=10)

        self.hand_status_label = tk.Label(status_frame, text="Hand: N/A", font=("Helvetica", 14), fg="#888888", bg="#2E2E2E")
        self.hand_status_label.pack(side=tk.LEFT, padx=10)
        
        self.camera_btn_text = tk.StringVar(value="Enable Camera (Air Pump)")
        if self.camera_controller.available:
            self.camera_btn = tk.Button(status_frame, textvariable=self.camera_btn_text, command=self.toggle_camera, font=("Helvetica", 12), bg="#4CAF50", fg="white")
            self.camera_btn.pack(side=tk.RIGHT, padx=10)
            
        # Keyboard Instructions
        instructions = tk.Label(self.root, text="A S D F G H J -> Sa Re Ga Ma Pa Dha Ni\nK L ; -> Higher Octave Sa Re Ga\nZ / X -> Shift Octave Down / Up\nSpace -> Sustain  |  Left/Right Mouse -> Pitch Bend (Meend)\nUp/Down Arrow -> Volume", 
                                font=("Helvetica", 12), fg="#B0C4DE", bg="#2E2E2E", justify=tk.CENTER)
        instructions.pack(pady=10)
        
        # Active Keys visualizer
        self.active_keys_label = tk.Label(self.root, text="Active Notes: None", font=("Helvetica", 18, "italic"), fg="#FF7F50", bg="#2E2E2E")
        self.active_keys_label.pack(pady=10)

    def bind_events(self):
        self.root.bind("<KeyPress>", self.on_key_press)
        self.root.bind("<KeyRelease>", self.on_key_release)
        self.root.bind("<Motion>", self.on_mouse_move)
        self.root.bind("<Configure>", self.on_window_resize)

    def on_window_resize(self, event):
        if event.widget == self.root:
            self.pitch_controller.update_center(event.width)

    def on_mouse_move(self, event):
        # Apply pitch bend based on horizontal mouse movement
        bend_factor = self.pitch_controller.calculate_bend_factor(event.x)
        self.sound_engine.set_pitch_bend(bend_factor)

    def on_key_press(self, event):
        key = event.keysym.lower()
        if key in self.held_keys:
            return  # Auto-repeat guard
            
        self.held_keys.add(key)
        
        # Volume controls
        if key == 'up':
            self.update_volume(0.05)
            self.held_keys.remove(key)
            return
        elif key == 'down':
            self.update_volume(-0.05)
            self.held_keys.remove(key)
            return
            
        # Octave Shift
        if key == 'z':
            self.current_octave_shift = max(-2, self.current_octave_shift - 1)
            self.update_labels()
            self.held_keys.remove(key)
            return
        elif key == 'x':
            self.current_octave_shift = min(2, self.current_octave_shift + 1)
            self.update_labels()
            self.held_keys.remove(key)
            return
            
        # Sustain
        if key == 'space':
            self.sound_engine.set_sustain(True, self.get_physically_held_frequencies())
            return
            
        note_name = get_note_from_key(key)
        if note_name:
            freq = get_frequency(note_name, self.current_octave_shift)
            if freq > 0:
                self.sound_engine.play_note(freq)
                self.update_labels()

    def on_key_release(self, event):
        key = event.keysym.lower()
        if key in self.held_keys:
            self.held_keys.remove(key)
            
        # Sustain Release
        if key == 'space':
            self.sound_engine.set_sustain(False, self.get_physically_held_frequencies())
            return
            
        note_name = get_note_from_key(key)
        if note_name:
            freq = get_frequency(note_name, self.current_octave_shift)
            if freq > 0:
                self.sound_engine.stop_note(freq)
                self.update_labels()

    def get_physically_held_frequencies(self):
        freqs = set()
        for k in self.held_keys:
            note = get_note_from_key(k)
            if note:
                freq = get_frequency(note, self.current_octave_shift)
                if freq > 0:
                    freqs.add(freq)
        return freqs

    def update_volume(self, delta):
        self.current_volume = max(0.0, min(1.0, self.current_volume + delta))
        self.sound_engine.set_volume(self.current_volume)
        self.update_labels()
        
    def update_air_pressure(self, pressure):
        self.camera_air_pressure = pressure
        self.sound_engine.set_air_pressure(pressure)
        # Use simple label config update inline since this is called frequently
        try:
            # We use after() because this callback is called from the camera thread
            self.root.after(0, lambda: self.air_pressure_label.config(text=f"Air Pressure: {int(self.camera_air_pressure*100):02d}%"))
        except:
            pass

    def update_hand_status(self, detected):
        self.is_hand_detected = detected
        try:
            status_text = "YES" if detected else "NO"
            color = "#00FF00" if detected else "#FF0000"
            self.root.after(0, lambda: self.hand_status_label.config(text=f"Hand: {status_text}", fg=color))
        except:
            pass

    def update_labels(self):
        octave_str = "Base" if self.current_octave_shift == 0 else f"{self.current_octave_shift}"
        self.octave_label.config(text=f"Octave: {octave_str}")
        self.volume_label.config(text=f"Master Vol: {int(self.current_volume*100)}%")
        
        active_notes = []
        for k in self.held_keys:
            n = get_note_from_key(k)
            if n:
                active_notes.append(n)
                
        if active_notes:
            self.active_keys_label.config(text=f"Active Notes: {' '.join(active_notes)}")
        else:
            self.active_keys_label.config(text="Active Notes: None")

    def toggle_camera(self):
        if self.camera_controller.running:
            self.camera_btn_text.set("Enable Camera (Air Pump)")
            self.camera_controller.stop()
            self.camera_btn.config(bg="#4CAF50")
            # Revert to 100% air pressure when camera is off
            self.update_air_pressure(1.0)
            self.hand_status_label.config(text="Hand: N/A", fg="#888888")
        else:
            self.camera_btn_text.set("Disable Camera")
            self.camera_controller.start()
            self.camera_btn.config(bg="#F44336")

    def run_demo(self):
        # Wait a second for UI to initialize
        time.sleep(1.0)
        
        demo_melody = [
            ('Sa', 0.5), ('Re', 0.5), ('Ga', 0.5), ('Ma', 0.5),
            ('Pa', 0.5), ('Dha', 0.5), ('Ni', 0.5), ("Sa'", 1.0)
        ]
        
        # Ensure base volume
        self.update_air_pressure(0.6)
        
        try:
            for note, duration in demo_melody:
                freq = get_frequency(note, 0)
                if freq:
                    self.sound_engine.play_note(freq)
                    self.root.after(0, lambda n=note: self.active_keys_label.config(text=f"Auto-Demo: {n}"))
                    time.sleep(duration * 0.8) # Play duration
                    self.sound_engine.stop_note(freq)
                    time.sleep(duration * 0.2) # Gap
                    
            self.root.after(0, self.update_labels)
        except Exception as e:
            print(f"Demo error: {e}")

    def on_close(self):
        self.camera_controller.stop()
        self.sound_engine.close()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = HarmoniumApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()
