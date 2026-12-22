"""What she remembers about the user, also after a restart.

One fact per line in memory.txt, which the user may read and change in Notepad.
"""
import os

FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "memory.txt")
MOST, LONGEST = 60, 140         # facts, and letters per fact
TOP = ("# What she remembers about you. One line each. Change or delete lines as you like,\n"
       "# then save. Lines starting with # are ignored. Never put passwords here: these\n"
       "# lines are sent to Google Gemini whenever you chat with her.\n")


def load():
    """The list of facts, or None if the file is there but cannot be read."""
    try:
        with open(FILE, encoding="utf-8-sig") as f:
            lines = [" ".join(line.split()) for line in f]
    except FileNotFoundError:
        return []
    except (OSError, ValueError):
        return None
    return [x for x in lines if x and not x.startswith("#")]


def save(facts):
    with open(FILE + ".new", "w", encoding="utf-8") as f:
        f.write(TOP + "".join(x + "\n" for x in facts))
    os.replace(FILE + ".new", FILE)     # never leaves a half-written file


def change(remember, forget):
    """Add and remove facts. False if that did not work."""
    if not remember and not forget:
        return True
    facts = load()
    if facts is None:
        return False
    facts = [x for x in facts if x not in forget]
    for fact in remember:
        fact = " ".join(fact.split()).lstrip("# ")[:LONGEST]
        if fact and fact.casefold() not in [x.casefold() for x in facts]:
            if len(facts) >= MOST:
                return False
            facts.append(fact)
    try:
        save(facts)
    except OSError:
        return False
    return True
