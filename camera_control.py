# camera_control.py
import cv2
import threading
import time
import os
import math

class CameraController:
    def __init__(self, update_air_pressure_callback, update_hand_status_callback):
        self.update_air_pressure_callback = update_air_pressure_callback
        self.update_hand_status_callback = update_hand_status_callback
        self.running = False
        self.thread = None
        self.cap = None

        self.current_air_pressure = 0.0
        self.ema_alpha = 0.15  # Smoothing factor. Lower = smoother but slower response.
        self.hand_detected = False

        self.available = False
        self._init_mediapipe()

    def _init_mediapipe(self):
        try:
            import mediapipe as mp
            from mediapipe.tasks import python
            from mediapipe.tasks.python import vision
            
            model_path = os.path.join(os.path.dirname(__file__), 'hand_landmarker.task')
            if not os.path.exists(model_path):
                print(f"Error: Model file not found at {model_path}. Please ensure it is downloaded.")
                return

            base_options = python.BaseOptions(model_asset_path=model_path)
            # We only need 1 hand to act as the pump
            options = vision.HandLandmarkerOptions(
                base_options=base_options,
                num_hands=1,
                min_hand_detection_confidence=0.5,
                min_hand_presence_confidence=0.5,
                min_tracking_confidence=0.5
            )
            self.detector = vision.HandLandmarker.create_from_options(options)
            self.mp_image_class = mp.Image
            self.mp_image_format = mp.ImageFormat
            self.available = True
        except ImportError as e:
            print(f"MediaPipe Tasks API not installed or unavailable: {e}. Camera control disabled.")
            self.available = False
        except Exception as e:
            print(f"Failed to initialize MediaPipe HandLandmarker: {e}")
            self.available = False

    def start(self):
        if not self.available:
            return
            
        self.running = True
        self.cap = cv2.VideoCapture(0)
        # Set a reasonable resolution for faster processing while maintaining enough pixels for detection
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        
        self.thread = threading.Thread(target=self._process_frames)
        self.thread.daemon = True
        self.thread.start()

    def stop(self):
        self.running = False
        if self.cap:
            self.cap.release()
        if self.thread:
            self.thread.join(timeout=2.0)
            
        # Ensure we notify UI that hand is gone
        if self.update_hand_status_callback:
            self.update_hand_status_callback(False)

    def _update_pressure_smoothed(self, target_pressure):
        """Applies Exponential Moving Average (EMA) to smooth the pressure changes."""
        self.current_air_pressure = (self.ema_alpha * target_pressure) + ((1.0 - self.ema_alpha) * self.current_air_pressure)
        
        # Clamp just to be safe
        self.current_air_pressure = max(0.0, min(1.0, self.current_air_pressure))

        if self.update_air_pressure_callback:
            self.update_air_pressure_callback(self.current_air_pressure)

    def _process_frames(self):
        # We process in a tight loop but allow minor sleep to yield thread if needed
        while self.running and self.cap.isOpened():
            success, frame = self.cap.read()
            if not success:
                time.sleep(0.01)
                continue

            # Flip horizontally for selfie view
            frame = cv2.flip(frame, 1)
            # Convert BGR (OpenCV default) to RGB (MediaPipe requirement)
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Create MediaPipe Image object
            mp_image = self.mp_image_class(image_format=self.mp_image_format.SRGB, data=rgb_frame)
            
            # Detect
            target_pressure = 0.0
            is_detected = False
            
            try:
                detection_result = self.detector.detect(mp_image)
                
                if detection_result.hand_landmarks:
                    is_detected = True
                    landmarks = detection_result.hand_landmarks[0] # Take the first hand
                    
                    # Calculate bounding box of the hand in normalized coordinates (0.0 to 1.0)
                    x_coords = [landmark.x for landmark in landmarks]
                    y_coords = [landmark.y for landmark in landmarks]
                    
                    min_x, max_x = min(x_coords), max(x_coords)
                    min_y, max_y = min(y_coords), max(y_coords)
                    
                    # The diagonal length of the bounding box gives a good estimate of apparent size
                    box_width = max_x - min_x
                    box_height = max_y - min_y
                    box_diagonal = math.sqrt(box_width**2 + box_height**2)
                    
                    # Map diagonal length to air pressure.
                    # Observation: 
                    # Hand far away -> diagonal ~ 0.15
                    # Hand very close -> diagonal ~ 0.8
                    min_diag = 0.15
                    max_diag = 0.8
                    
                    # Normalize between 0.0 and 1.0 based on those thresholds
                    normalized_size = (box_diagonal - min_diag) / (max_diag - min_diag)
                    
                    # Clamp it
                    target_pressure = max(0.0, min(1.0, normalized_size))
            except Exception as e:
                print(f"MediaPipe detection error: {e}")
                
            # Invoke status callback only when status changes to avoid UI spam
            if is_detected != self.hand_detected:
                self.hand_detected = is_detected
                if self.update_hand_status_callback:
                    self.update_hand_status_callback(is_detected)
            
            # Smoothly transition to the target pressure (whether 0 or actual detected pressure)
            self._update_pressure_smoothed(target_pressure)
            
            # Give CPU a tiny breather
            time.sleep(0.01)
