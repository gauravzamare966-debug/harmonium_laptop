# pitch_controller.py

class PitchController:
    def __init__(self, root_width):
        self.root_width = root_width
        self.center_x = root_width / 2
        # Max bend up or down (in semitones)
        # 2 semitones is a standard whole-step bend (meend)
        self.max_bend_semitones = 2.0 

    def update_center(self, width):
        self.root_width = width
        self.center_x = width / 2

    def calculate_bend_factor(self, mouse_x):
        """
        Calculates the pitch multiplier based on horizontal mouse position.
        Center = 1.0
        Left = down to max bend
        Right = up to max bend
        """
        # Normalize between -1.0 and 1.0
        # Check boundary
        mouse_x = max(0, min(self.root_width, mouse_x))
        
        norm_x = (mouse_x - self.center_x) / self.center_x
        
        # Deadzone in the center to easily stay perfectly in tune
        if abs(norm_x) < 0.05:
            return 1.0
            
        # Bend semitones based on position
        bend_semi = norm_x * self.max_bend_semitones
        
        # Convert semitones to frequency multiplier
        # Factor = 2 ^ (semitones / 12)
        factor = 2 ** (bend_semi / 12.0)
        return factor
