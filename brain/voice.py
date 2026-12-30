"""The droid's voice: turns text into speech and plays it on the speakers.

Run this file on its own to download the voice and hear a test line. It does
not use Claude or the API key. droid.py uses it to speak each reply.

The voice model (about 350 MB) is kept outside this repo, so it never reaches
GitHub or OneDrive:  C:\\Users\\<you>\\.droid-brain\\voice
"""

import urllib.request
from pathlib import Path

import numpy as np
import sounddevice
from kokoro_onnx import Kokoro

# ---------- Settings you can change ----------

VOICE = "am_puck"   # others to try: am_michael, am_adam, af_heart, bm_george
SPEED = 1.0         # 1.2 talks faster, 0.8 talks slower
PITCH = 1.15        # 1.0 is the voice's natural pitch, higher is squeakier
BUZZ = 0.35         # metallic wobble: 0 is none, 0.5 is a lot
VOLUME = 0.85       # 0 is silent, 1 is as loud as it goes

# ---------- Where the voice model lives ----------

VOICE_FOLDER = Path.home() / ".droid-brain" / "voice"
MODEL_FILE = VOICE_FOLDER / "kokoro-v1.0.onnx"
VOICES_FILE = VOICE_FOLDER / "voices-v1.0.bin"
DOWNLOAD_FROM = ("https://github.com/thewh1teagle/kokoro-onnx/releases/"
                 "download/model-files-v1.0/")

PLAY_RATE = 48000   # sound samples per second sent to the speakers


def download_if_missing(file):
    """Fetch one model file the first time it is needed."""
    if file.exists():
        return
    file.parent.mkdir(parents=True, exist_ok=True)

    def show_progress(blocks, block_size, total):
        done = min(blocks * block_size, total)
        print(f"\r  [voice] downloading {file.name}: "
              f"{done // 1_000_000} of {total // 1_000_000} MB", end="")

    # Download under a temporary name, then rename. If the download is cut
    # off, we never mistake half a file for a whole one.
    partial = file.with_name(file.name + ".part")
    urllib.request.urlretrieve(DOWNLOAD_FROM + file.name, partial, show_progress)
    partial.replace(file)
    print()


def add_droid_effect(sound, rate):
    """Make a human voice sound like it comes from a small metal head.

    sound is a long list of numbers, one for each tiny moment of the wave.
    Changing the numbers changes what you hear.
    """
    # 1. Buzz: turn the volume up and down 70 times a second.
    time = np.arange(len(sound)) / rate
    wobble = np.sin(2 * np.pi * 70 * time)
    sound = (1 - BUZZ) * sound + BUZZ * sound * wobble

    # 2. Hollow head: add a quieter copy, 7 thousandths of a second late.
    delay = int(rate * 0.007)
    echoed = sound.copy()
    echoed[delay:] += 0.5 * sound[:-delay]

    # 3. Small speaker: split the sound into its pitches, turn down the deep
    #    ones (below 900) and the very high ones (above 5000), and rejoin it.
    pitches = np.fft.rfft(echoed)
    hertz = np.fft.rfftfreq(len(echoed), 1 / rate)
    pitches /= np.sqrt(1 + (900 / np.maximum(hertz, 1)) ** 4)
    pitches /= np.sqrt(1 + (hertz / 5000) ** 6)
    sound = np.fft.irfft(pitches, len(echoed))

    # 4. Grit: push the loud parts until they flatten, like a cheap speaker.
    sound = np.tanh(2.2 * sound / max(np.abs(sound).max(), 1e-6))
    return sound / max(np.abs(sound).max(), 1e-6)


class Voice:
    """Loads the voice model once, then speaks as often as you like."""

    def __init__(self):
        download_if_missing(MODEL_FILE)
        download_if_missing(VOICES_FILE)
        self.kokoro = Kokoro(str(MODEL_FILE), str(VOICES_FILE))

    def make_sound(self, text):
        """Turn text into sound, ready to play at PLAY_RATE."""
        # To raise the pitch, we ask for slower speech and then play it back
        # faster. The two speed changes cancel out, and the pitch stays high.
        sound, rate = self.kokoro.create(text, voice=VOICE, speed=SPEED / PITCH,
                                         lang="en-us")
        rate = int(rate * PITCH)
        sound = add_droid_effect(sound, rate)

        # Work out the in-between values so it fits the speakers' rate.
        seconds = len(sound) / rate
        moments = np.arange(int(seconds * PLAY_RATE)) / PLAY_RATE
        sound = np.interp(moments, np.arange(len(sound)) / rate, sound)

        # A little silence at the end, so the last word isn't clipped.
        silence = np.zeros(int(PLAY_RATE * 0.2))
        return (VOLUME * np.concatenate([sound, silence])).astype(np.float32)

    def speak(self, text):
        """Say the text out loud, and wait until it is finished."""
        sound = self.make_sound(text)
        sounddevice.wait()  # if a clip is still playing, let it finish first
        sounddevice.play(sound, PLAY_RATE)
        sounddevice.wait()


if __name__ == "__main__":
    print("Loading the voice...")
    voice = Voice()
    print("Speaking. You should hear a test line now.")
    voice.speak("Voice box online. I was told to say something, "
                "and this is something.")
    print("Done.")
