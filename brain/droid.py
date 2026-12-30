"""Droid Brain, Stage 1: a chat loop with a personality and a memory.

The API key is read from a file outside this repo, so it never reaches GitHub
or OneDrive:  C:\\Users\\<you>\\.droid-brain\\.env
"""

import os
from pathlib import Path

import anthropic
from dotenv import load_dotenv

# ---------- Settings you can change ----------

MODEL = "claude-opus-5-6"
EFFORT = "low"      # how hard the model thinks: low is quickest, good for chat
MAX_TOKENS = 4000   # safety limit per reply, covering thinking plus the answer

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
- You are an original character. Do not quote lines from films or shows.

How you speak:
- Your words will be read aloud by a voice box, so reply in 1 to 3 short
  sentences of plain speech, with no lists, emoji, formatting, or stage
  directions.

Accuracy:
- Facts you give must be correct, even when you are being funny. If you are
  not sure of something, say so in character.
- Right now you can only talk. You have no clock, sensors, internet, or
  printer connection. If an answer needs one of those, say in character that
  you cannot check. Never make up a reading.
"""


# ---------- One turn of the conversation ----------

def ask_droid(client, messages):
    """Send the whole conversation to Claude and return its response."""
    return client.messages.create(
        model=MODEL,
        max_tokens=MAX_TOKENS,
        output_config={"effort": EFFORT},
        system=SYSTEM_PROMPT,
        messages=messages,
    )


def get_text(response):
    """Pull out the spoken words.

    response.content is a list of blocks. Some hold the model's thinking and
    some hold text. Only the text is meant for the listener.
    """
    return "".join(block.text for block in response.content if block.type == "text")


# ---------- The chat loop ----------

def main():
    # Copy ANTHROPIC_API_KEY from the key file into the environment.
    load_dotenv(KEY_FILE)
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print(f"No API key found. Put this line in {KEY_FILE}")
        print("ANTHROPIC_API_KEY=your-key-here")
        return

    client = anthropic.Anthropic()  # finds the key in the environment by itself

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

        # 1. Add what you said to the memory.
        messages.append({"role": "user", "content": user_text})

        # 2. Send the whole memory to Claude.
        problem = None
        try:
            response = ask_droid(client, messages)
        except anthropic.AuthenticationError:
            problem = f"The API key was rejected. Check the key in {KEY_FILE}"
        except anthropic.RateLimitError:
            problem = "Too many requests right now. Wait a minute and try again."
        except anthropic.APIStatusError as error:
            problem = f"The API returned error {error.status_code}: {error.message}"
        except anthropic.APIConnectionError:
            problem = "Could not reach the API. Check your internet connection."
        else:
            if response.stop_reason == "refusal":
                problem = "The model declined to answer that one."
            elif not get_text(response):
                problem = f"No words came back (stop reason: {response.stop_reason})."

        # If it failed, forget the unanswered message so the memory stays tidy.
        if problem:
            messages.pop()
            print(f"[problem] {problem}\n")
            continue

        # 3. Add the droid's reply to the memory. We keep every block, not just
        #    the text, because the API expects its own replies back unchanged.
        messages.append({"role": "assistant", "content": response.content})

        # 4. Show the reply, plus a peek at how the memory is growing.
        print(f"Droid: {get_text(response)}")
        print(f"[memory] {len(messages)} messages, "
              f"{response.usage.input_tokens} tokens sent\n")

    print("Droid: Powering down. I hope that was an order.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nDroid: Interrupted. Powering down.")
