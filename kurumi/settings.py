"""Everything that is easy to tune: sizes, times, distances and what she says."""
import os

from . import brain

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))      # the DesktopPet folder
STATE_FILE = os.path.join(HERE, "pet_state.json")
LINES_FILE = os.path.join(HERE, "lines.txt")
LOG_FILE = os.path.join(HERE, "pet_error.log")
TITLE = brain.NAME
CLASS_NAME = "PngtuberDesktopPet"

# ---- things that are easy to tune ----------------------------------------
# Two looks. sizes: height at 100% scaling. crop: part of the picture that is used,
# with room to sway. unit: picture pixels per "pixel" in the distances further down.
# eyes: middle of each iris and of the glass around it.
# head: height of head and shoulders, for everything that should match her face.
LOOKS = {
    "body": {"folder": "sprites_body", "sizes": {"Tiny": 150, "Small": 205},
             "crop": (14, 50, 840, 954), "unit": 0.68, "head": 475, "face": (428, 354),
             "shorter": 0.62, "narrower": 0.88,
             "eyes": ((352, 370, 343, 370), (489, 365, 487, 359))},
    "head": {"folder": "sprites", "sizes": {"Tiny": 130, "Small": 180},
             "crop": (100, 16, 1199, 699), "unit": 1.0, "head": 683, "face": (650, 420),
             "eyes": ((539, 446, 525, 443), (740, 436, 737, 427))},
}
SIZE_NAMES = ("Tiny", "Small")
SIZES_OFFERED = ("Tiny",)       # add "Small" to get the Size menu back
BREATH_AMOUNT = 0.014           # how much taller she gets when breathing in
BREATH_SECONDS = 3.6
# Distances below are in pixels of the 1299 wide head picture.
LEAN_X, LEAN_Y = 26, 13         # how far her head leans towards the mouse
LEAN_REACH = 450                # smaller = she reacts more to a mouse nearby
LEAN_SPEED = 5.0
EYE_X, EYE_Y = 13, 9            # how far her eyes move towards the mouse
EYE_REACH, EYE_SPEED = 170, 12.0
IRIS, GLASS = (41, 48), 68      # sizes of her iris and of the glass around it
SWAY, SWAY_SECONDS = 9, 4.2     # hair moving gently all the time
SWING_MAX = 38                  # hair swinging when she is moved or jumps
SWING_SPEED, SWING_DAMPING = 8.0, 0.16
SHARPNESS = 1.3                 # pictures are kept this much bigger than shown
BLINK_EVERY = (2.5, 6.0)
BLINK_SECONDS = 0.13
REACTION_SECONDS = 1.3
JUMP_SECONDS = 0.38
JUMP_HEIGHT = 0.09              # part of the height of her head
ANNOYED_CLICKS = 4              # this many clicks ...
ANNOYED_WINDOW = 2.0            # ... within this many seconds
ANNOYED_SECONDS = 4.0
RELIEVED_SECONDS = 0.9
SLEEP_SIZE = 0.71               # the lying picture is drawn bigger than the others
LIE_DOWN_SECONDS, GRUMPY_SECONDS = 0.5, 1.6
BAR_SIZE = 0.8                  # size of her bar; 1.0 is how it was first
BAR_GROW = 0.28                 # seconds for her bar to come out
POUT_AFTER, SLEEP_AFTER = 5 * 60, 15 * 60       # seconds without a click
TALK_EVERY = (20 * 60, 30 * 60)
HOP_EVERY = (60, 150)           # seconds between trips along the taskbar
HOPS = (2, 5)                   # hops per trip
HOP_LENGTH, HOP_HEIGHT = 0.28, 0.13     # parts of her width and of her head
CROUCH_SECONDS, AIR_SECONDS, LAND_SECONDS = 0.13, 0.36, 0.17
WALK_CHANCE = 0.75              # the other trips are hops
STEPS = (4, 10)                 # steps per walk
STEP_LENGTH, STEP_SECONDS = 0.36, 0.6   # part of her width; 0.36 fits the pictures
HURRY, HURRY_SPEED = 6, 1.6     # more steps than this: she walks this much faster
WALK_START = 0.35               # seconds until she walks at full speed, also to stop
SETTLE_SECONDS = 0.45           # small bounce after walking or landing
IDLE_EVERY = (7, 18)            # seconds between small moves while nothing happens
IDLE_MOVES = {"look": 3.0, "rock": 2.8, "stretch": 1.9, "tilt": 2.2}    # and how long
SLEEPY_AFTER = 10 * 60          # without a click: slow blinks, her head nods
PAT_RUBS, PAT_WINDOW = 3, 1.6   # turns of the mouse on her head within so many seconds
PAT_SECONDS, PAT_TOO_LONG, PAT_REST = 1.3, 8.0, 10.0
THROW_SPEED, THROW_MOST = 900, 3200     # pixels per second at 100% scaling
GRAVITY, BOUNCE = 3000, 0.45
BATTERY_LOW, BATTERY_OK = 15, 25        # per cent
FOCUS_CHOICES = (15, 25, 50)
HUNGRY_AFTER = 4 * 3600         # seconds since her last snack
FULL_AFTER = 3                  # snacks within ten minutes
EAT_SECONDS = 2.4
DANCE_SECONDS, DANCE_BEAT = 7.0, 0.42
# Bored: only her head shows, staring at the user. Every kind once before one is repeated:
# zoomies = all passes below, creep = only the first, stop = she stops halfway and then
# runs off, side = her head comes out of the left or right edge of the screen.
PEEK_KINDS = ("zoomies", "creep", "stop", "side")
PEEK_AFTER = 5 * 60             # seconds without a click; once, until someone clicks her again
PEEK_PASSES = ((17.0, 1.5), (3.4, 0.5), (1.7, 0.3), (0.5, 0.2), (0.25, 0.2), (0.25, 0.6))
                                # seconds to cross the screen, and until the next time
PEEK_SIZE = 1.0                 # her head compared with her normal head
PEEK_ROWS, CAUGHT_ROWS = 505, 600       # of the picture above the taskbar: to her nose, to her chin
SINK_SECONDS, CAUGHT_SECONDS = 0.45, 1.5
STOP_STARE, STOP_DASH = 3.0, 0.35       # seconds: standing still, then to the edge
SIDE_OUT, SIDE_STARE, SIDE_BACK = 4.0, 3.5, 0.3
FOLLOW_SECONDS = 10 * 60        # then she stops following the mouse
HIDE_MINUTES, REMIND_MAX = 10, 20       # if no time is given; number of reminders
ALARM_SECONDS = 120             # a reminder stays this long, or until you click her
LOOK_SECONDS = 2.2              # after a trip she looks at you
LETTERS_PER_SECOND = 22
VOICE_LETTERS = 14              # slower when she speaks aloud, to match her voice
READ_SECONDS = 3.5              # how long a bubble stays after the last letter
DOUBLE_CLICK_SECONDS = 0.45     # opens the chat box
CHATS_PER_DAY = 200             # questions she sends to Gemini, at most
# Affection: 0 to 100 points, 20 for each heart.
LOVE_START, LOVE_A_DAY = 50, 25         # points she can gain per day, at most
LOVE_PAT, LOVE_SNACK, LOVE_CHAT, LOVE_CAUGHT, LOVE_THROW = 2, 4, 1, 1, -5
HEART_SECONDS = 2.5             # small hearts rise when she is pleased
MOOD_LINE_CHANCE = 0.35         # sweet or sulky lines instead of those in lines.txt
DRAG_PIXELS = 6
SNAP_PIXELS = 30                # dropped this close to the taskbar: stand on it
IDLE_MS, ACTIVE_MS, SLEEP_MS, PEEK_MS = 50, 25, 110, 15

# What she says in special moments. Change them as you like.
PAT_LINES = ("Ehehe... I mean, stop that!", "Hmph. You may continue.", "Mmm... a bit to the left.")
PAT_ENOUGH = ("Enough! You are ruining my hair!", "Hands off! I am a princess, not a cat!")
WAKE_LINES = ("Five more minutes...", "Who dares to wake me?!", "I was dreaming of tomato juice...",
              "Mmh... is it night yet?")
CAUGHT_LINES = ("You saw nothing!", "Tch. You caught me.", "I was just... inspecting your taskbar!",
                "Fine, you win. This time.")
MISSED_LINES = ("Too slow!", "You didn't even try to catch me!", "Hehe. Did you see that?",
                "I was watching you. The whole time.")
THROW_LINES = ("Ow! How dare you!", "I am NOT a ball!", "Again! ...I mean, never again!",
               "My glasses! You monster!")
HUNGRY_LINES = ("I'm starving! Right-click me and give me a snack.",
                "A princess should not have to beg for cookies.",
                "Feed me or I will nibble on your taskbar.")
FULL_LINES = ("I'm full! Are you trying to make me roll?", "No more! My dress has limits.")
SNACKS = {"Cookie": "Crunchy! Acceptable.", "Strawberry": "Sweet! You have some taste after all.",
          "Tomato juice": "Mmm, red. My favourite!"}
SWEET_LINES = ("You are my favourite human. Tell nobody.", "I saved you a seat on my taskbar.",
               "I'm glad you are here. ...What? I said nothing!", "You work so hard. I noticed.")
SULKY_LINES = ("Hmph. I am not talking to you.", "Some humans give headpats. Just saying.",
               "My heart is cold. A cookie might warm it.")
HEART_UP = ("My heart grew a bit. Don't let it go to your head!", "Fine. You earned another heart.")
HEART_DOWN = ("You just lost a heart. Think about that.", "That cost you a heart, meanie!")
# for the chat: how she feels with 0 to 5 hearts
FEELINGS = ("deeply offended, cold and sulky", "sulky, hard to please", "cool and teasing",
            "teasing but fond", "warm and sweet, hides it badly", "adoring and openly sweet")
FOCUS_DONE = "Time's up! You did it! Now take a break."
BATTERY_LINE = "The battery is almost empty! Plug us in, quick!"
CHARGING_LINE = "Phew, power! I was not scared at all."
# name: from this hour, until this hour, lines (one of them, once a day)
GREETINGS = {
    "morning": (6, 11, ("Good morning. You may begin serving me.", "Morning! Where is my breakfast?")),
    "lunch": (12, 14, ("Lunch time! Go eat something.", "Stop working and eat. I want crumbs.")),
    "evening": (18, 22, ("Still here? Go home already!", "It's evening. Work can wait, I can't.")),
    "late": (22, 24, ("It's so late! Even vampires think you should sleep.",)),
}

SMILE, BLINK, PANIC = "00_smile_closed", "04_blink", "06_panicked"
SURPRISED, LAUGHING, ANNOYED = "07_surprised", "08_laughing", "09_annoyed"
POUT, HALF_OPEN, OPEN = "01_pout", "02_smile", "05_talking_happy"
NERVOUS = "03_nervous"
MOOD_FACES = {"happy": HALF_OPEN, "laughing": LAUGHING, "surprised": SURPRISED,
              "annoyed": ANNOYED, "nervous": NERVOUS, "pout": POUT}
FACES = (NERVOUS, SMILE, BLINK, PANIC, SURPRISED, LAUGHING, ANNOYED, POUT, HALF_OPEN, OPEN)
DANCE = {-1: "walk_left_3", 1: "walk_right_3"}          # one leg up
SIDES = 16                      # pictures of two steps, made by make_side_walk.py
SIDE = {1: tuple(f"side_right_{n:02}" for n in range(SIDES)),
        -1: tuple(f"side_left_{n:02}" for n in range(SIDES))}
STIFF_EYES = (BLINK, LAUGHING, PANIC)       # faces where the eyes do not follow
WALK_LOWER = 19                 # in the dancing pictures her head is this much lower
PLACES = {"open_calculator": "calc.exe", "open_youtube": "https://www.youtube.com/",
          "open_google": "https://www.google.com/"}
SEARCH = {"search_google": "https://www.google.com/search?q=",
          "search_youtube": "https://www.youtube.com/results?search_query="}
SLEEPING, GRUMPY = "sleeping", "grumpy"     # made by tools/make_sleep_sprites.py
STARE, GRIN = "peek_stare", "peek_grin"    # made by make_peek_sprites.py
MOUTHS = (HALF_OPEN, OPEN, HALF_OPEN, SMILE, OPEN, HALF_OPEN, SMILE)
BUBBLE_FILL, BUBBLE_LINE, BUBBLE_TEXT = (255, 252, 255), (150, 110, 190), (50, 35, 60)

CHAT_FILL, CHAT_PINK, CHAT_RED = (247, 236, 252), (226, 176, 214), (200, 40, 80)
