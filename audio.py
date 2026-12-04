"""
Turn text into a chord progression, then into a .wav file you can play.

Uses only things that come with Python. No installs.

Run it:   python audio.py [english|french] "some text here"
Makes:    progression.wav
"""

import math
import struct
import sys
import wave

from chords import read_args, show, text_to_chords

SAMPLE_RATE = 22050        # samples per second. Fine for simple tones.
SECONDS_PER_CHORD = 1.0
MIDDLE_C_HZ = 261.63
OUTPUT_FILE = "progression.wav"


def semitones_to_hz(semitones):
    """How many semitones above middle C -> pitch in Hz."""
    return MIDDLE_C_HZ * 2 ** (semitones / 12)


def chord_to_pitches(chord):
    """Pick the actual pitches to play for one chord. Returns a list of Hz."""
    notes = chord["notes"]  # semitones above C, can be high up

    # Keep every chord near the middle so B does not sound way higher than C.
    # Bottom note lands between G (below middle C) and F# (above it).
    bottom = notes[0] % 12
    if bottom > 6:
        bottom -= 12
    move = bottom - notes[0]
    notes = [note + move for note in notes]

    # Add the root again one octave down, for a bit of bass.
    notes = [notes[0] - 12] + notes

    return [semitones_to_hz(note) for note in notes]


def render_chord(pitches):
    """Make the sound of one chord. Returns a list of numbers from -1 to 1."""
    samples = []
    for i in range(int(SAMPLE_RATE * SECONDS_PER_CHORD)):
        t = i / SAMPLE_RATE

        # Volume: tiny fade-in (no click), then slow fade-out like a plucked string.
        volume = min(t / 0.02, 1) * math.exp(-2.5 * t)

        # Add up every note. Each is a sine wave plus a quiet 2nd harmonic
        # (twice the pitch), which sounds warmer than a bare sine.
        total = 0
        for hz in pitches:
            total += math.sin(2 * math.pi * hz * t)
            total += 0.3 * math.sin(2 * math.pi * hz * 2 * t)

        samples.append(volume * total / len(pitches) / 1.3)
    return samples


def write_wav(samples, filename):
    """Save samples as a mono 16-bit wav file."""
    with wave.open(filename, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SAMPLE_RATE)
        for s in samples:
            f.writeframes(struct.pack("<h", int(s * 32767 * 0.8)))


if __name__ == "__main__":
    language, text = read_args()
    print(f"[{language}] {text}\n")

    chords = text_to_chords(text, language)
    show(chords)

    if chords:
        all_samples = []
        for chord in chords:
            all_samples += render_chord(chord_to_pitches(chord))
        write_wav(all_samples, OUTPUT_FILE)
        print()
        print(f"Wrote {OUTPUT_FILE}  ({len(chords)} chords, {len(chords) * SECONDS_PER_CHORD:.0f} seconds)")
