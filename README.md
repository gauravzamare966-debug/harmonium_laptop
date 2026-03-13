# Digital Harmonium (Laptop Keyboard)

A digital harmonium prototype that turns your laptop keyboard into a musical instrument.
It uses real-time audio synthesis to support polyphony (chords), volume expression, sustain, and Indian classical-style pitch bending (meend).

## Features
- **Keyboard Map**: A S D F G H J mapped to Sa Re Ga Ma Pa Dha Ni respectively.
- **Polyphony**: Play multiple keys at once.
- **Pitch Bend (Meend)**: Move your mouse horizontally (left/right) to bend the pitch smoothly.
- **Volume Control**: Arrow Up/Down.
- **Sustain**: Hold Spacebar to sustain notes (simulate air pump pressure).
- **Octaves**: Use K, L, ; for the higher octave notes, and 'z'/'x' to shift base octave.
- **Auto-Demo**: A simple raga sequence plays automatically when you start the program.
- **Camera mode (Optional)**: Move hands apart/together to control volume (simulate pumping).

## Setup Instructions

1. **Install Python 3.8+** (if not already installed).
2. **Install dependencies**:
   Open a terminal in this directory and run:
   ```bash
   pip install -r requirements.txt
   ```
3. **Run the Application**:
   ```bash
   python main.py
   ```

## Folder Structure
- `main.py`: Tkinter UI and main event loop.
- `sound_engine.py`: Uses `sounddevice` and `numpy` to generate real-time synthesized harmonium sound.
- `key_mapper.py`: Maps QWERTY keyboard strokes to musical frequencies based on Indian scales.
- `pitch_controller.py`: Tracks mouse movement and translates it to a pitch-bend multiplier.
- `camera_control.py`: (Optional module) Uses OpenCV/MediaPipe for gesture volume control.

Enjoy your digital harmonium!
