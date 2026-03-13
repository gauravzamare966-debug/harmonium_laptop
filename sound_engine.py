import numpy as np
import sounddevice as sd
import threading

# Audio settings
SAMPLE_RATE = 44100
BLOCK_SIZE = 1024

class SoundEngine:
    def __init__(self):
        self.active_notes = {}  # dict of frequency -> state
        self.lock = threading.Lock()
        
        # Audio controls
        self.global_volume = 0.5
        self.air_pressure = 1.0   # 1.0 = normal pressure (keyboard mode)
        self.pitch_bend_factor = 1.0  # 1.0 = normal
        self.sustain = False
        
        self.stream = sd.OutputStream(
            samplerate=SAMPLE_RATE,
            blocksize=BLOCK_SIZE,
            channels=1,
            callback=self._audio_callback
        )
        self.stream.start()

    def play_note(self, freq):
        with self.lock:
            if freq not in self.active_notes:
                self.active_notes[freq] = {'phase': 0.0, 'releasing': False, 'amp': 0.0}
            else:
                # If note was releasing, catch it and attack again
                self.active_notes[freq]['releasing'] = False

    def stop_note(self, freq):
        with self.lock:
            if freq in self.active_notes:
                if self.sustain:
                    # Do not release if sustain is active
                    pass
                else:
                    self.active_notes[freq]['releasing'] = True

    def set_sustain(self, state, physically_held_freqs):
        with self.lock:
            self.sustain = state
            if not state:
                # Release notes that are not physically held
                for f in self.active_notes:
                    if f not in physically_held_freqs:
                        self.active_notes[f]['releasing'] = True

    def set_pitch_bend(self, bend_multiplier):
        self.pitch_bend_factor = bend_multiplier

    def set_volume(self, vol):
        # clamp volume between 0.0 and 1.0
        self.global_volume = max(0.0, min(1.0, vol))
        
    def set_air_pressure(self, pressure):
        # Smooth modifier based on camera distance (0.0 = fading out, 1.0 = max volume)
        self.air_pressure = pressure

    def _audio_callback(self, outdata, frames, time, status):
        with self.lock:
            if not self.active_notes:
                outdata.fill(0)
                return
                
            buffer = np.zeros(frames, dtype=np.float32)
            notes_to_remove = []
            
            for freq, state in self.active_notes.items():
                # Apply pitch bend
                current_freq = freq * self.pitch_bend_factor
                
                # Time array for this block to continue the phase
                t = (np.arange(frames) + state['phase']) / SAMPLE_RATE
                state['phase'] += frames
                
                # Synthesize harmonium-like sound
                # Fundamental + odd harmonics (square-like) + some even harmonics for richness
                w = 2 * np.pi * current_freq * t
                wave = (0.5 * np.sin(w) + 
                        0.25 * np.sin(2*w) + 
                        0.15 * np.sin(3*w + np.pi/4) +
                        0.05 * np.sin(4*w) +
                        0.05 * np.sin(5*w))
                        
                # Handle envelope (linear interpolation over block to avoid clicks)
                start_amp = state['amp']
                target_amp = 0.0 if state['releasing'] else 1.0
                
                amps = np.linspace(start_amp, target_amp, frames, endpoint=False)
                state['amp'] = target_amp
                
                # Mark for removal if completely released
                if state['releasing'] and state['amp'] < 0.01:
                    notes_to_remove.append(freq)
                
                buffer += wave * amps
                
            for freq in notes_to_remove:
                del self.active_notes[freq]
                
            # Master Volume combined with simulated Air Pressure and soft clipping
            # Multiply by 0.3 generally to prevent chords from clipping easily
            final_volume = self.global_volume * self.air_pressure * 0.3
            buffer *= final_volume
            buffer = np.clip(buffer, -1.0, 1.0)
            
            outdata[:, 0] = buffer

    def close(self):
        self.stream.stop()
        self.stream.close()
