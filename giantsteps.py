"""
Turn text into a chord progression. Works in English and French.

Every letter does exactly ONE job:
  - set the root note   (12 letters)
  - set the mode        ( 7 letters)
  - play a degree       ( 7 letters)   <- only these make sound

Root and mode stick until a new one comes. A degree letter plays the chord on
that degree of the current root + mode. No root or no mode yet = no chord.
Accents are ignored (é = e).  Example, English "the": t=major, h=F#, e=I -> "F#"

Run it:   python chords.py [english|french] "some text here"
"""

import sys
import unicodedata

# ---------------------------------------------------------------------------
# THE BIG DICT. One mapping per language, 26 letters used exactly once each.
# Each language has its own letter frequencies, so its own pocket:
#   middle letters -> the 12 notes (so no note is much rarer than another)
#   common letters -> common choices (I, V, major, minor)
#   rare letters   -> weird choices (vii, locrian)
# To add a language: copy a block, re-pick letters by how common they are.
# c, d, f, g are their own note in both languages (easy to remember).
# Keep in sync with the copy inside index.html.
# ---------------------------------------------------------------------------
LANGUAGES = {
    "english": {
        "demo": "To be, or not to be, that is the question",
        # middle letters, 1.9% to 6.1% of English  (about 3x spread)
        "notes": {"c": "C", "u": "C#", "d": "D", "p": "D#", "l": "E", "f": "F",
                  "h": "F#", "g": "G", "w": "G#", "r": "A", "y": "A#", "m": "B"},
        "modes": {"t": "ionian", "o": "aeolian", "b": "mixolydian", "k": "dorian",
                  "j": "lydian", "q": "phrygian", "x": "locrian"},
        "degrees": {"e": 1, "a": 5, "i": 4, "n": 6, "s": 2, "v": 3, "z": 7},
    },
    "french": {
        "demo": "Au clair de la lune, mon ami Pierrot",
        # French is top-heavy (e alone is 17%). Middle letters run 0.9% to 6.4%
        # (about 7x spread): flatter would leave too few letters to play chords.
        "notes": {"c": "C", "u": "C#", "d": "D", "q": "D#", "o": "E", "f": "F",
                  "l": "F#", "g": "G", "b": "G#", "m": "A", "v": "A#", "p": "B"},
        "modes": {"t": "ionian", "r": "aeolian", "h": "mixolydian", "j": "dorian",
                  "w": "lydian", "k": "phrygian", "x": "locrian"},
        "degrees": {"e": 1, "a": 5, "s": 4, "i": 6, "n": 2, "y": 3, "z": 7},
    },
}

# Safety net: every letter used exactly once, in every language.
for name, table in LANGUAGES.items():
    used = list(table["notes"]) + list(table["modes"]) + list(table["degrees"])
    assert sorted(used) == list("abcdefghijklmnopqrstuvwxyz"), name + ": bad letters"

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

# Steps (semitones) from the root to each of the 7 notes of the mode.
MODE_STEPS = {
    "ionian":     [0, 2, 4, 5, 7, 9, 11],
    "dorian":     [0, 2, 3, 5, 7, 9, 10],
    "phrygian":   [0, 1, 3, 5, 7, 8, 10],
    "lydian":     [0, 2, 4, 6, 7, 9, 11],
    "mixolydian": [0, 2, 4, 5, 7, 9, 10],
    "aeolian":    [0, 2, 3, 5, 7, 8, 10],
    "locrian":    [0, 1, 3, 5, 6, 8, 10],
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
    return {"root": root, "mode": mode, "degree": degree, "name": name,
            "notes": notes}  # notes = semitones above C, used by audio.py


def text_to_chords(text, language="english"):
    """Read the text letter by letter. Return a list of chords (dicts)."""
    table = LANGUAGES[language]
    root = None  # nothing chosen yet
    mode = None
    chords = []
    for letter in plain_letters(text):
        if letter in table["notes"]:
            root = table["notes"][letter]
        elif letter in table["modes"]:
            mode = table["modes"][letter]
        elif root is not None and mode is not None:  # must be a degree letter
            chord = make_chord(root, mode, table["degrees"][letter])
            chord["letter"] = letter  # remember who caused it
            chords.append(chord)
    return chords


def read_args():
    """Command line: optional language name first, then the text."""
    args = sys.argv[1:]
    language = args.pop(0) if args and args[0] in LANGUAGES else "english"
    return language, " ".join(args) or LANGUAGES[language]["demo"]


def show(chords):
    """Print the progression, then a table of why each chord happened."""
    if not chords:
        print("No chords. Need a root note and a mode before any degree can play.")
        return
    print(" | ".join(chord["name"] for chord in chords))
    print()
    print(f"{'letter':<8}{'key':<18}{'degree':<8}chord")
    for chord in chords:
        key = chord["root"] + " " + chord["mode"]
        print(f"{chord['letter']:<8}{key:<18}{chord['degree']:<8}{chord['name']}")


if __name__ == "__main__":
    language, text = read_args()
    print(f"[{language}] {text}\n")
    show(text_to_chords(text, language))
