"""
LA VERSION PLUS SYMPA EN THEORIE

Turn text into a chord progression. Works in English and French.

Every letter does exactly ONE job:
  - set the root note   (12 letters)
  - set the mode        ( 7 letters)
  - play a degree       ( 7 letters)   <- only these make sound

The root starts as C, so the first sound needs only a mode and a degree.
Root and mode stick until a new one comes. A degree letter plays the chord on
that degree of the current root + mode. No mode yet = no chord.
Accents are ignored (é = e).

Run it:   python chords.py [english|french] "some text here"
See map:  python chords.py map [english|french]
"""

import sys
import unicodedata

START_ROOT = "C"

# ---------------------------------------------------------------------------
# THE MAPPING. One ranked list of jobs, most common letter first. Edit to taste.
#   1-2    a degree and a mode, so sound starts fast (root is already C)
#   3-21   more degrees, modes and notes. Notes follow the circle of fifths
#          away from C: C, G F, D Bb, A Eb, E Ab, B Db. Closer to C = commoner.
#   22-26  the weird stuff: lydian, F# (the tritone), phrygian, vii, locrian
# ---------------------------------------------------------------------------
ROLES = [
    ("degree", 1),  #  1  I
    ("mode", "ionian"),  #  2  major
    ("degree", 5),  #  3  V
    ("mode", "aeolian"),  #  4  minor
    ("degree", 4),  #  5  IV
    ("note", "C"),  #  6  home
    ("degree", 6),  #  7  vi
    ("note", "G"),  #  8  1 fifth up
    ("note", "F"),  #  9  1 fifth down
    ("degree", 2),  # 10  ii
    ("note", "D"),  # 11  2 up
    ("mode", "mixolydian"),  # 12
    ("note", "A#"),  # 13  2 down (Bb)
    ("mode", "dorian"),  # 14
    ("note", "A"),  # 15  3 up
    ("degree", 3),  # 16  iii
    ("note", "D#"),  # 17  3 down (Eb)
    ("note", "E"),  # 18  4 up
    ("note", "G#"),  # 19  4 down (Ab)
    ("note", "B"),  # 20  5 up
    ("note", "C#"),  # 21  5 down (Db)
    ("mode", "lydian"),  # 22
    ("note", "F#"),  # 23  tritone, as far from C as it gets
    ("mode", "phrygian"),  # 24
    ("degree", 7),  # 25  vii (diminished)
    ("mode", "locrian"),  # 26  most gloomy
]

# Each language is just its letters, most common first.
LANGUAGES = {
    "english": {
        "demo": "To be, or not to be, that is the question",
        "letters": "etaoinshrdlcumwfgypbvkjxqz",
    },
    "french": {
        "demo": "Au clair de la lune, mon ami Pierrot",
        "letters": "easitnruoldcmpvqfbghjxyzwk",
    },
}

# Match them up: most common letter gets the first job, and so on down.
TABLES = {name: dict(zip(info["letters"], ROLES)) for name, info in LANGUAGES.items()}

# Safety net: 26 jobs, and every language uses all 26 letters once.
assert len(ROLES) == 26
for name, info in LANGUAGES.items():
    assert sorted(info["letters"]) == list("abcdefghijklmnopqrstuvwxyz"), name

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

# Steps (semitones) from the root to each of the 7 notes of the mode.
MODE_STEPS = {
    "ionian": [0, 2, 4, 5, 7, 9, 11],
    "dorian": [0, 2, 3, 5, 7, 9, 10],
    "phrygian": [0, 1, 3, 5, 7, 8, 10],
    "lydian": [0, 2, 4, 6, 7, 9, 11],
    "mixolydian": [0, 2, 4, 5, 7, 9, 10],
    "aeolian": [0, 2, 3, 5, 7, 8, 10],
    "locrian": [0, 1, 3, 5, 6, 8, 10],
}

# 3rd and 5th above the chord root (semitones) -> suffix on the chord name.
CHORD_KINDS = {(4, 7): "", (3, 7): "m", (3, 6): "dim"}


def plain_letters(text):
    """Lowercase a-z only. Accents dropped: é -> e, ç -> c."""
    text = text.lower().replace("œ", "oe").replace("æ", "ae")
    text = unicodedata.normalize("NFD", text)  # é becomes e + accent mark
    return [c for c in text if "a" <= c <= "z"]


def make_chord(root, mode, degree):
    """Build the chord on one degree (1 to 7) of a root + mode."""
    start = NOTE_NAMES.index(root)
    scale = [start + step for step in MODE_STEPS[mode]]
    scale = scale + [note + 12 for note in scale]  # two octaves, no running off the end
    first = degree - 1
    notes = [scale[first], scale[first + 2], scale[first + 4]]  # every other note
    gaps = (notes[1] - notes[0], notes[2] - notes[0])
    name = NOTE_NAMES[notes[0] % 12] + CHORD_KINDS[gaps]
    return {
        "root": root,
        "mode": mode,
        "degree": degree,
        "name": name,
        "notes": notes,
    }  # notes = semitones above C, used by audio.py


def text_to_chords(text, language="english"):
    """Read the text letter by letter. Return a list of chords (dicts)."""
    table = TABLES[language]
    root = START_ROOT
    mode = None  # no mode yet
    chords = []
    for letter in plain_letters(text):
        kind, value = table[letter]
        if kind == "note":
            root = value
        elif kind == "mode":
            mode = value
        elif mode is not None:  # a degree, and we know the mode
            chord = make_chord(root, mode, value)
            chord["letter"] = letter  # remember who caused it
            chords.append(chord)
    return chords


def read_args():
    """Command line: optional language name first, then the text."""
    args = sys.argv[1:]
    language = args.pop(0) if args and args[0] in LANGUAGES else "english"
    return language, " ".join(args) or LANGUAGES[language]["demo"]


def show_map(language):
    """Print which job every letter has, most common letter first."""
    for letter, (kind, value) in TABLES[language].items():
        print(f"{letter}  {kind:<7}{value}")


def show(chords):
    """Print the progression, then a table of why each chord happened."""
    if not chords:
        print("No chords. Need a mode before any degree can play.")
        return
    print(" | ".join(chord["name"] for chord in chords))
    print()
    print(f"{'letter':<8}{'key':<18}{'degree':<8}chord")
    for chord in chords:
        key = chord["root"] + " " + chord["mode"]
        print(f"{chord['letter']:<8}{key:<18}{chord['degree']:<8}{chord['name']}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["map"]:
        show_map(sys.argv[2] if len(sys.argv) > 2 else "english")
    else:
        language, text = read_args()
        print(f"[{language}] {text}\n")
        show(text_to_chords(text, language))
