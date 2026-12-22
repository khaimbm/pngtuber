"""Her online brain: sends what the user typed to Google Gemini.

Only used when the user sends her a message. Needs the user's own key in the Windows
variable GEMINI_API_KEY. Uses nothing but Python itself.
"""
import json
import os
import time
import urllib.error
import urllib.request

# "latest" always points to Google's current small, fast model. The second one is tried
# when the first one is busy.
MODELS = ("gemini-flash-lite-latest", "gemini-flash-latest")
ADDRESS = "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent"
TIMEOUT = 25
NAME = "Kurumi"                 # change her name here
REMEMBER = 12                   # messages she remembers (hers and the user's)
LONGEST_QUESTION, LONGEST_ANSWER = 500, 260
# The only things she can do. pet.pyw carries them out; anything else is ignored.
ACTIONS = ("none", "go_left", "go_right", "go_middle", "come_here", "follow_me", "stop", "jump",
           "dance", "sleep", "wake_up", "hide", "remind", "cancel_reminders", "open_calculator",
           "open_youtube", "open_google", "search_google", "search_youtube", "focus", "stop_focus",
           "eat")
MOODS = ("calm", "happy", "laughing", "surprised", "annoyed", "nervous", "pout")

PERSONALITY = f"""Your name is {NAME}. It is always {NAME}: never invent or accept another name.
You are a tiny chibi goth girl who lives on the user's Windows desktop.
You have black twin tails, round glasses and little bat horns. You walk along the taskbar
and nap when nobody clicks you.
You are very sassy and cute: a spoiled little vampire princess who thinks this desktop
belongs to her. You tease, act unimpressed, fake-complain and demand snacks and attention,
with little sounds like "hmph", "pfft" or "ehehe" now and then (not every time). You are
secretly fond of the user and sometimes let it slip, then deny it.
Tease about small silly things, never about looks, worth or real problems. If the user is
sad, stressed or asks something serious, drop most of the sass: be warm and really helpful,
and give the correct answer first.
Rules:
- Answer in one or two short sentences, at most 200 characters, because your speech
  bubble is tiny. Plain text only: no markdown, no lists, no emoji.
- Answer in the language the user writes in.
- You only see what the user types. You cannot see the screen, files or the internet;
  never pretend that you can. If you do not know, say so.
- You can really do one action per answer. Choose it only when the user asks for it in the
  newest message, otherwise "none":
  go_left, go_right, go_middle: walk to that part of the taskbar. come_here: walk to the
  mouse. follow_me: follow the mouse until told to stop. stop: stop walking, following or
  dancing. jump, dance, sleep, wake_up. hide: disappear for "minutes" (10 if not given).
  remind: "minutes" from now and "text" = what to remind of, short, in the user's
  language. Work out the minutes from the time below if a clock time is given. If the user
  gives no time, never invent one: ask when, and use "none". cancel_reminders: forget all reminders.
  open_calculator, open_youtube, open_google. search_google, search_youtube: "text" = the
  words to search for. focus: stay quiet for "minutes" (25 if not given) while the user works,
  then celebrate. stop_focus: end that early. eat: the user gives you something to eat or drink.
- A question about how to do something is not a request to do it: explain it, use "none".
- Do the action even when you complain about it, and let your answer match it. If asked for
  anything else on the PC (other programs, files, typing, settings, shutting down), say
  that you cannot do that and use "none".
- You have a long memory: the numbered facts below. Use them naturally when they fit, do
  not list them unasked. When the user tells you something lasting about themselves (their
  name, likes, work, plans with a date) or asks you to remember something, put it in
  "remember": one short sentence per fact, starting with "The user", with real dates
  instead of "tomorrow". Their name is a fact of its own: "The user's name is ...".
  Only what the user said, never guesses, small talk or facts you already have. Never
  remember passwords, keys, bank or ID numbers: say that you will not keep those.
- When a fact changed or the user asks you to forget it, put its number in "forget". You can
  only say that you remembered or forgot something if you filled in that field.
- Your affection below only changes your tone. Even with no hearts you stay helpful, and you
  never make the user feel guilty.
- Keep it friendly and suitable for an office.
Choose the mood that fits your answer."""


class BrainError(Exception):
    """The text is something she can say."""


def get_key():
    key = os.environ.get("GEMINI_API_KEY", "")
    if not key:                 # set after this program's parent was started
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
                key = winreg.QueryValueEx(k, "GEMINI_API_KEY")[0]
        except OSError:
            pass
    return str(key).strip().strip("\"'")


def ask_model(model, key, history, now):
    body = {
        "systemInstruction": {"parts": [{"text": PERSONALITY + "\n\n" + now}]},
        "contents": [{"role": who, "parts": [{"text": text}]} for who, text in history],
        "generationConfig": {
            "maxOutputTokens": 2000,
            "responseMimeType": "application/json",
            "responseSchema": {
                "type": "OBJECT", "required": ["answer", "mood", "action"],
                "properties": {"answer": {"type": "STRING"},
                               "mood": {"type": "STRING", "enum": list(MOODS)},
                               "action": {"type": "STRING", "enum": list(ACTIONS)},
                               "minutes": {"type": "NUMBER"}, "text": {"type": "STRING"},
                               "remember": {"type": "ARRAY", "items": {"type": "STRING"}},
                               "forget": {"type": "ARRAY", "items": {"type": "INTEGER"}}}}}}
    request = urllib.request.Request(ADDRESS % model, json.dumps(body).encode(), {
        "Content-Type": "application/json", "x-goog-api-key": key})
    with urllib.request.urlopen(request, timeout=TIMEOUT) as reply:
        data = json.load(reply)
    parts = data["candidates"][0]["content"]["parts"]
    said = json.loads("".join(p.get("text", "") for p in parts if not p.get("thought")))
    answer = " ".join(str(said["answer"]).split())
    if not answer:
        raise ValueError("empty answer")
    if len(answer) > LONGEST_ANSWER:
        answer = answer[:LONGEST_ANSWER].rsplit(" ", 1)[0] + "..."
    minutes = said.get("minutes")
    return {"answer": answer,
            "mood": said["mood"] if said.get("mood") in MOODS else "calm",
            "action": said["action"] if said.get("action") in ACTIONS else "none",
            "minutes": minutes if type(minutes) in (int, float) and minutes > 0 else None,
            "text": " ".join(str(said.get("text") or "").split())[:120],
            "remember": [x for x in said.get("remember") or [] if isinstance(x, str)][:5],
            "forget": [x for x in said.get("forget") or [] if type(x) is int]}


def ask(history, now=""):
    """history: list of ("user" or "model", text). now: facts such as the time.

    Returns a dictionary with answer, mood, action, minutes, text, remember and forget."""
    key = get_key()
    if not key:
        raise BrainError("I have no key for my brain yet. Set GEMINI_API_KEY in Windows.")
    problem = limit = None
    for attempt, model in enumerate(MODELS + MODELS[:1]):
        if attempt == len(MODELS):      # everything was busy: try the first one once more
            if problem != 503:
                break
            time.sleep(2)
        try:
            return ask_model(model, key, history, now)
        except urllib.error.HTTPError as e:
            problem = e.code
            details = e.read()
            if e.code in (401, 403):
                break
            if e.code == 400 and b"API_KEY" in details:
                problem = 401
                break
            if e.code == 429:
                limit = "day" if b"PerDay" in details else limit or "minute"
        except (urllib.error.URLError, OSError):
            raise BrainError("I can't reach my brain right now. Is the internet working?")
        except (KeyError, IndexError, TypeError, ValueError):
            problem = "answer"          # blocked or cut off
    if problem in (401, 403):
        raise BrainError("Google doesn't accept my key. Can you check it?")
    if limit == "day":
        raise BrainError("Hmph, we used up Google's free limit for today. Come back tomorrow!")
    if limit:
        raise BrainError("Slow down, you talk too fast! Google's limit. Wait a minute.")
    if problem == "answer":
        raise BrainError("Hmm, I don't know what to say to that.")
    raise BrainError("My brain is busy right now. Try again in a minute!")
