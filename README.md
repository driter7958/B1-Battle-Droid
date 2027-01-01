# B1 Battle Droid

A life-size, 3D-printed B1 battle droid with a brain. You type an order, and it thinks it over, answers in character, and says the answer out loud in a small metallic voice.

The body is still being built. The brain already runs on a Windows PC.

| ![Droid head and neck after its first coat of paint](images/PXL_20250708_214635568.jpg) | ![Painted hips and legs standing together](images/PXL_20250930_135713903.jpg) |
| :---: | :---: |
| Head and neck, July 2025 | Hips and legs, September 2025 |

## What the brain can do

- **Hold a conversation.** It remembers everything said since it was switched on.
- **Stay in character.** It is dutiful, literal-minded, and a little worried about following orders correctly.
- **Speak out loud.** The voice is made on the computer itself, then given a droid sound with buzz, echo, and grit.
- **Play recorded phrases.** It picks a sound clip that fits the moment and plays it before or after its reply.
- **Use tools.** It can check the clock and wipe its own memory when ordered to.
- **Keep going when something breaks.** If the voice or clips fail, it carries on by typing.

## How it works

```mermaid
flowchart LR
    A[You type an order] --> B[droid.py]
    B <--> C[Claude API]
    B <--> D[Tools: clock, memory wipe, clip picker]
    B --> E[voice.py: speech and droid effect]
    B --> F[clips.py: recorded phrases]
    E --> G[Speaker]
    F --> G
```

| File | Job |
| --- | --- |
| [`brain/droid.py`](brain/droid.py) | The chat loop, personality, memory, and tools |
| [`brain/voice.py`](brain/voice.py) | Turns text into speech with [Kokoro](https://github.com/thewh1teagle/kokoro-onnx) and adds the droid effect |
| [`brain/clips.py`](brain/clips.py) | Finds and plays the recorded phrases |

## Run it yourself

You need Windows, Python 3.10 to 3.14, speakers, and an [Anthropic API key](https://platform.claude.com/). Using the API costs money, and each message sends the whole conversation again, so long chats cost more.

**1. Get the code and install the parts** (in PowerShell)

```powershell
git clone https://github.com/driter7958/B1-Battle-Droid.git
cd B1-Battle-Droid
python -m venv .venv
.venv\Scripts\python -m pip install -r brain\requirements.txt
```

**2. Save your API key outside this folder**

Create the file `C:\Users\<you>\.droid-brain\.env` with this one line:

```
ANTHROPIC_API_KEY=your-key-here
```

Never put the key in this repository.

**3. Test the voice**

```powershell
.venv\Scripts\python brain\voice.py
```

The first run downloads the voice model, which is about 350 MB.

**4. Wake up the droid**

```powershell
.venv\Scripts\python brain\droid.py
```

Type `forget` to wipe its memory, or `quit` to power it down.

**Recorded phrases are optional.** The sound clips are not included here. To use your own `.mp3` files, change `CLIPS_FOLDER` in `brain/clips.py`. Without them, the droid prints a notice and carries on.

## Make it yours

| Setting | File | What it changes |
| --- | --- | --- |
| `SYSTEM_PROMPT` | `droid.py` | Personality and standing orders |
| `VOICE_ON` | `droid.py` | `False` gives you a silent droid that only types |
| `VOICE`, `SPEED`, `PITCH` | `voice.py` | Which voice it uses and how it talks |
| `BUZZ` | `voice.py` | How metallic it sounds |

## Progress

- [x] Print and paint the head and neck
- [x] Print and assemble the hips and legs
- [x] Brain: conversation, tools, voice, and recorded phrases
- [ ] Finish the body
- [ ] Add a microphone so it can hear orders
- [ ] Save its memory between power-downs
- [ ] Wire the voice box into the droid

## Build gallery

| | | |
| :---: | :---: | :---: |
| ![Head from the side, before paint](images/PXL_20250622_192504616.jpg) | ![Back of the head, before paint](images/PXL_20250622_192511736.jpg) | ![Printed legs leaning on the workbench](images/PXL_20250702_135935835.jpg) |
| Head, before paint | Back of the head | First legs |
| ![Hips and legs during assembly, with the head on the bench](images/PXL_20250823_220849109.jpg) | ![Painted hips and legs, close up](images/PXL_20250930_135659859.jpg) | ![Head from the front, before paint](images/PXL_20250622_192500020.MP.jpg) |
| Hips and legs coming together | Painted hips and legs | Head from the front |

More builds at [Peli's Sci-Fi Workshop](https://driter7958.github.io/Peli_sci-fi_workshop/).

## License

Released under [CC0 1.0](LICENSE). This is a fan-made project and is not affiliated with or endorsed by Lucasfilm or Disney.
