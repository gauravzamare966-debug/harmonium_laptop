# key_mapper.py

# Mapping Indian Classical notes to standard Western intervals
# Sa Re Ga Ma Pa Dha Ni
# C  D  E  F  G  A  B  (for standard scale)

# We define a base frequency for Sa. Middle C (C4) is ~261.63 Hz.
BASE_SA_FREQ = 261.63

# Note intervals in semitones relative to Sa
NOTE_INTERVALS = {
    'Sa': 0,
    'Re': 2,
    'Ga': 4,
    'Ma': 5,
    'Pa': 7,
    'Dha': 9,
    'Ni': 11,
    "Sa'": 12, # Higher octave Sa
    "Re'": 14,
    "Ga'": 16,
    "Ma'": 17
}

# Key mapping from Laptop keyboard to Notes
KEY_MAP = {
    'a': 'Sa',
    's': 'Re',
    'd': 'Ga',
    'f': 'Ma',
    'g': 'Pa',
    'h': 'Dha',
    'j': 'Ni',
    'k': "Sa'",
    'l': "Re'",
    ';': "Ga'",
    "'": "Ma'"
}

def get_frequency(note_name, octave_shift=0):
    """
    Returns the frequency in Hz for a given note name.
    octave_shift: 0 is default, -1 is lower octave, 1 is higher octave.
    """
    if note_name not in NOTE_INTERVALS:
        return 0.0
    
    semitones = NOTE_INTERVALS[note_name]
    # Calculate frequency: f = f0 * (2 ** (n / 12))
    # Add octave shift (1 octave = 12 semitones)
    total_semitones = semitones + (octave_shift * 12)
    freq = BASE_SA_FREQ * (2 ** (total_semitones / 12.0))
    return freq

def get_note_from_key(key_char):
    """
    Returns the note name for a given keyboard character if mapped, else None.
    """
    key_char = key_char.lower()
    return KEY_MAP.get(key_char, None)
