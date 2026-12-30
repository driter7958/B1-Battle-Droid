"""The droid's recorded phrases: finds the sound clips and plays them.

Run this file on its own to check every clip and hear one. It does not use
Claude or the API key.

The clips stay in their own folder, outside this repo, so they are never
uploaded to GitHub.
"""

import random
from pathlib import Path

import numpy as np
import sounddevice
import soundfile

# ---------- Settings you can change ----------

CLIP_VOLUME = 0.85   # 0 is silent, 1 is as loud as it goes

# One of these is picked at random when the droid warms up.
WARM_UP_CLIPS = [
    "roger roger 1",
    "roger roger 2",
    "roger roger 3",
    "im ready for anything",
    "im ready to go",
    "battle mode active",
]

# Where the clips live. parents[3] means "go up from this file to the
# DDBattleDroid folder". If you move the clips, change this line.
CLIPS_FOLDER = (Path(__file__).resolve().parents[3]
                / "Animatronic Mods and Links"
                / "MikeCosciaBackPlateSpeakerMods"
                / "Battle Droid Sound Files")


class Clips:
    """Knows the name of every clip, and plays them by name."""

    def __init__(self):
        # Turn "067 roger roger 1.mp3" into the name "roger roger 1", and
        # remember which file it came from.
        self.files = {}
        for file in sorted(CLIPS_FOLDER.glob("*.mp3")):
            name = file.stem.lstrip("0123456789").strip()
            self.files[name] = file
        if not self.files:
            raise FileNotFoundError(f"No .mp3 clips found in {CLIPS_FOLDER}")

    def names(self):
        return list(self.files)

    def play(self, name):
        """Start a clip and return at once, without waiting for it to end.

        That lets the voice get its next sentence ready while the clip plays.
        """
        sound, rate = soundfile.read(self.files[name], dtype="float32")
        # A little silence at the end, so the last word isn't clipped.
        silence = np.zeros((int(rate * 0.2),) + sound.shape[1:], dtype="float32")
        sounddevice.wait()  # let anything already playing finish first
        sounddevice.play(CLIP_VOLUME * np.concatenate([sound, silence]), rate)

    def play_warm_up(self):
        """Play a random warm-up clip and wait for it to finish."""
        choices = [name for name in WARM_UP_CLIPS if name in self.files]
        if choices:
            self.play(random.choice(choices))
            sounddevice.wait()


if __name__ == "__main__":
    clips = Clips()
    broken = 0
    for name, file in clips.files.items():
        try:
            soundfile.read(file)
        except Exception as error:
            broken += 1
            print(f"Cannot read {file.name}: {error}")
    print(f"Found {len(clips.files)} clips, {broken} of them broken.")
    print("You should hear one warm-up clip now.")
    clips.play_warm_up()
    print("Done.")
