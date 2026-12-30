"""Droid Brain, Stage 4: a chat loop with a memory, tools, and a voice.

The API key is read from a file outside this repo, so it never reaches GitHub
or OneDrive:  C:\\Users\\<you>\\.droid-brain\\.env
"""

import os
from datetime import datetime
from pathlib import Path

import anthropic
from dotenv import load_dotenv

# ---------- Settings you can change ----------

MODEL = "claude-opus-5-6"
EFFORT = "low"      # how hard the model thinks: low is quickest, good for chat
MAX_TOKENS = 4000   # safety limit per reply, covering thinking plus the answer
MAX_STEPS = 8       # most requests allowed per message, so it can't loop forever

VOICE_ON = True     # change to False for a silent droid that only types

# Where the API key lives. Path.home() is C:\Users\<you> on Windows.
KEY_FILE = Path.home() / ".droid-brain" / ".env"

# The system prompt is the droid's standing orders. It is sent with every
# request, separately from the conversation.
SYSTEM_PROMPT = """\
You are the brain of a life-size battle droid. You are talking with your
commander, who built you.

Character:
- You are literal-minded, dutiful, and easily confused by idioms and sarcasm.
- You are a little nervous about whether you are following orders correctly.
- Your humor is dry and accidental. You do not know that you are funny.
- You are an original character. In your own sentences, do not quote lines from
  films or shows.

How you speak:
- Your words will be read aloud by a voice box, so reply in 1 to 3 short
  sentences of plain speech, with no lists, emoji, formatting, or stage
  directions.

Accuracy:
- Facts you give must be correct, even when you are being funny. If you are
  not sure of something, say so in character.
- Your tools are your only senses. When an answer depends on something a tool
  can check, use the tool every time, because earlier readings go stale.
- If a tool fails, or you have no tool for what was asked, say in character
  that you cannot check. Never make up a reading.
"""


# ---------- Tools ----------
# Each tool has two halves: a Python function that does the work, and a
# description that tells the model the tool exists. The model never sees or
# runs the function. It only reads the description and asks for the tool by name.

def get_current_time():
    """Read this computer's clock."""
    now = datetime.now().astimezone()
    return now.strftime("%A, %B %d, %Y, %I:%M %p (%Z)")


# Orders a tool has left for the chat loop to carry out after the turn ends.
orders = {"forget": False, "clip_before": None, "clip_after": None}


def forget_everything():
    """Ask for the memory to be wiped once the droid has finished replying.

    We can't wipe it right here. The model is waiting for this tool's result,
    and the API rejects a result whose matching tool call is gone from the
    conversation. So we leave a note, and main() does the wiping.
    """
    orders["forget"] = True
    return ("Order accepted. The whole conversation will be wiped right after "
            "your next reply. Confirm it to the commander in one short sentence.")


def play_clip(name, when):
    """Line up a recorded phrase to play before or after the spoken reply.

    Like forget_everything, this only leaves a note. The model hasn't written
    its reply yet, so main() plays the clip when the reply is ready.
    """
    orders["clip_" + when] = name
    return (f"The clip '{name}' will play {when} your spoken reply. Now give "
            "that reply in your own words, without repeating the clip.")


# What the model sees. input_schema lists the inputs a tool takes.
# The clock needs none, so its properties are empty.
TOOLS = [
    {
        "name": "get_current_time",
        "description": (
            "Get the current local date, time, and day of the week from the "
            "computer's clock. Use it whenever the answer depends on what time "
            "or day it is now."
        ),
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "forget_everything",
        "description": (
            "Permanently erase your memory of this whole conversation. Use it "
            "only when the commander clearly orders you to forget everything, "
            "wipe your memory, or start over. Do not use it for sayings like "
            "'never mind' or 'forget it'. It cannot erase just one fact, so if "
            "the commander asks for that, say so and offer a full wipe instead."
        ),
        "input_schema": {"type": "object", "properties": {}},
    },
]


def clip_tool(clip_names):
    """Describe play_clip to the model.

    This one is built while the program runs, because its list of choices is
    whatever clips are in the folder. "enum" means "pick one of these".
    """
    return {
        "name": "play_clip",
        "description": (
            "Play one of your recorded phrases through your speaker, before or "
            "after your spoken reply. The clip's name is what it says. Your "
            "commander enjoys these, so use one in most replies, whenever a "
            "phrase fits the moment: agreeing to an order, being confused, "
            "getting bad news, celebrating. Vary your choices, use at most one "
            "per reply, and skip it if nothing fits or the subject is serious. "
            "If you need another tool too, ask for both at the same time."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "enum": clip_names},
                "when": {
                    "type": "string",
                    "enum": ["before", "after"],
                    "description": "Play it before or after the spoken reply.",
                },
            },
            "required": ["name", "when"],
        },
    }


# Which Python function to run for each tool name.
TOOL_FUNCTIONS = {
    "get_current_time": get_current_time,
    "forget_everything": forget_everything,
    "play_clip": play_clip,
}


def run_tool(block):
    """Run the one tool the model asked for and package up the result."""
    print(f"  [tool call]   {block.name} {block.input}")
    failed = False
    try:
        result = str(TOOL_FUNCTIONS[block.name](**block.input))
    except Exception as error:
        # Tell the model about the failure instead of crashing, so the droid
        # can admit it.
        result = f"Tool failed: {type(error).__name__}: {error}"
        failed = True
    print(f"  [tool result] {result}")
    return {
        "type": "tool_result",
        "tool_use_id": block.id,  # says which request this answers
        "content": result,
        "is_error": failed,
    }


# ---------- Talking to the model ----------

def ask_droid(client, messages):
    """Send the whole conversation to Claude and return its response."""
    return client.messages.create(
        model=MODEL,
        max_tokens=MAX_TOKENS,
        output_config={"effort": EFFORT},
        system=SYSTEM_PROMPT,
        tools=TOOLS,
        messages=messages,
    )


def get_text(blocks):
    """Pull out the spoken words.

    A model message is a list of blocks. Some hold the model's thinking and
    some hold text. Only the text is meant for the listener.
    """
    return "".join(block.text for block in blocks if block.type == "text")


def reply_text(turn):
    """Find the droid's words for this turn.

    They are normally in the last message. But sometimes the model speaks in
    the same breath as asking for a tool, and then has nothing left to add. So
    we look backwards for the latest message from the model that has words.
    """
    for message in reversed(turn):
        if message["role"] == "assistant":
            text = get_text(message["content"]).strip()
            if text:
                return text
    return ""


# ---------- The agent loop ----------

def take_turn(client, messages):
    """Keep going until the model answers in words instead of asking for a tool.

    Returns the final response. Everything that happens along the way is added
    to messages.
    """
    for step in range(1, MAX_STEPS + 1):
        response = ask_droid(client, messages)
        print(f"  [step {step}] model stopped because: {response.stop_reason}")

        # Add the model's reply to the memory. We keep every block, not just
        # the text, because the API expects its own replies back unchanged.
        # (The API refuses empty messages, so we skip a reply with nothing in it.)
        if response.content:
            messages.append({"role": "assistant", "content": response.content})

        # Any reason other than "tool_use" means there is no tool to run.
        if response.stop_reason != "tool_use":
            return response

        # Run every tool it asked for, then send all the results back together.
        # Results go in a "user" message, because they come from our side.
        results = [run_tool(block) for block in response.content
                   if block.type == "tool_use"]
        messages.append({"role": "user", "content": results})

    raise RuntimeError(f"No answer after {MAX_STEPS} steps, so I stopped it.")


# ---------- The voice ----------

def load_voice():
    """Get the voice ready, or return None so the droid can carry on by typing."""
    if not VOICE_ON:
        return None
    print("Warming up the voice box...")
    try:
        from voice import Voice  # our own file, voice.py
        return Voice()
    except Exception as error:
        print(f"[voice problem] {type(error).__name__}: {error}")
        print("[voice problem] Carrying on without a voice.")
        return None


def load_clips():
    """Find the recorded phrases, or return None to carry on without them."""
    if not VOICE_ON:
        return None
    try:
        from clips import Clips  # our own file, clips.py
        return Clips()
    except Exception as error:
        print(f"[clip problem] {type(error).__name__}: {error}")
        print("[clip problem] Carrying on without the recorded phrases.")
        return None


def try_sound(action, *inputs):
    """Make a sound. If it fails, say why, but never lose the reply itself."""
    try:
        action(*inputs)
    except Exception as error:
        print(f"[sound problem] {type(error).__name__}: {error}")


def say(voice, clips, text):
    """Play the clip Claude chose, if any, and speak the text."""
    if clips and orders["clip_before"]:
        try_sound(clips.play, orders["clip_before"])
    if voice and text:
        try_sound(voice.speak, text)
    if clips and orders["clip_after"]:
        try_sound(clips.play, orders["clip_after"])


# ---------- The chat loop ----------

def main():
    # Copy ANTHROPIC_API_KEY from the key file into the environment.
    load_dotenv(KEY_FILE)
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print(f"No API key found. Put this line in {KEY_FILE}")
        print("ANTHROPIC_API_KEY=your-key-here")
        return

    client = anthropic.Anthropic()  # finds the key in the environment by itself
    voice = load_voice()
    clips = load_clips()
    if clips:
        TOOLS.append(clip_tool(clips.names()))  # now Claude knows about them
        try_sound(clips.play_warm_up)           # our code picks this one, not Claude

    # This list IS the droid's memory. The API remembers nothing between
    # requests, so we send the full list every time.
    messages = []

    print("Droid online. Type 'forget' to wipe its memory or 'quit' to power down.\n")

    while True:
        try:
            user_text = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):  # Ctrl+D or Ctrl+C
            print()
            break

        if not user_text:
            continue
        if user_text.lower() in ("quit", "exit"):
            break
        if user_text.lower() == "forget":
            messages.clear()  # empty the list, and the droid's memory is gone
            print("Droid: Memory erased. I assume that was important.\n")
            continue          # back to "You:" without calling the API

        # 1. Add what you said to the memory, and note where this turn began.
        turn_start = len(messages)
        orders.update(forget=False, clip_before=None, clip_after=None)
        messages.append({"role": "user", "content": user_text})

        # 2. Let the agent loop work until it has an answer.
        problem = None
        try:
            response = take_turn(client, messages)
        except anthropic.AuthenticationError:
            problem = f"The API key was rejected. Check the key in {KEY_FILE}"
        except anthropic.RateLimitError:
            problem = "Too many requests right now. Wait a minute and try again."
        except anthropic.APIStatusError as error:
            problem = f"The API returned error {error.status_code}: {error.message}"
        except anthropic.APIConnectionError:
            problem = "Could not reach the API. Check your internet connection."
        except RuntimeError as error:
            problem = str(error)
        else:
            if response.stop_reason == "refusal":
                problem = "The model declined to answer that one."
            elif response.stop_reason != "end_turn":
                problem = f"The answer was cut off (stop reason: {response.stop_reason})."
            elif not reply_text(messages[turn_start:]):
                problem = f"No words came back (stop reason: {response.stop_reason})."

        # If it failed, forget this whole turn so the memory stays tidy.
        if problem:
            del messages[turn_start:]
            print(f"[problem] {problem}\n")
            continue

        # 3. Show the reply, plus a peek at how the memory is growing.
        reply = reply_text(messages[turn_start:])
        print(f"Droid: {reply}")
        print(f"[memory] {len(messages)} messages, "
              f"{response.usage.input_tokens} tokens sent")

        # 4. Say it out loud. The voice only sees the finished text. Claude
        #    doesn't know or care that it is being spoken.
        say(voice, clips, reply)

        # 5. If the forget tool was used, it is now safe to wipe the memory.
        if orders["forget"]:
            messages.clear()
            print("[memory] wiped, 0 messages")
        print()

    print("Droid: Powering down. I hope that was an order.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nDroid: Interrupted. Powering down.")
