# Kurumi, a desktop pet for Windows

<img src="sprites_peek/peek_grin.png" width="360" alt="Kurumi, a chibi vampire girl with round glasses, grinning">

Kurumi is a tiny, sassy vampire princess who lives on your Windows taskbar. She walks around, reacts to your mouse, reminds you of things, and can chat with you through Google Gemini.

Kurumi is an original character by [khaimbm](https://github.com/khaimbm). Her chibi version and poses were made from that idea with the help of Google Gemini. The app was built with [Claude Code](https://claude.com/claude-code).

## Features

**She feels alive**
- Breathes, blinks, sways her hair, and follows the mouse with her eyes and head
- Walks and hops along the taskbar, and dances
- Reacts to clicks, headpats (rub the mouse over her head), dragging and throwing
- Gets bored after 5 minutes without a click and peeks at you from behind the taskbar or the screen edge. Click her to catch her!
- Curls up and sleeps after 15 minutes, and is grumpy when you wake her
- Has 5 hearts of affection that change her mood
- Hides while a full-screen window covers her monitor

**She helps**
- Speech bubbles every 20 to 30 minutes: drink water, stretch, small electrical engineering facts
- Focus timer: 15, 25 or 50 minutes. She stays quiet, then celebrates with you
- Reminders, set by chatting with her
- Greetings through the day and a low battery warning

**She talks** (optional)
- Chat through Google Gemini with your own API key
- Remembers facts about you between chats. You can read, edit or erase them
- Can do a fixed list of things when you ask in the chat, such as walking somewhere, setting a reminder, or opening the calculator, YouTube or Google. The AI cannot run commands or touch your files
- Speaks aloud. This is off every time she starts

## What you need

- Windows 10 or 11 (made and tested on Windows 10)
- Python 3.13 from [python.org](https://www.python.org/downloads/), with the `py` launcher

## Install

1. Download this project: **Code > Download ZIP** and unpack it, or use `git clone`.
2. Open PowerShell in the project folder and run:

   ```powershell
   py -3.13 -m pip install -r requirements.txt
   ```

   Only Pillow is required. Without `numpy` and `opencv-python-headless` she still runs, but her hair, head and eyes do not move.

## Run

Double-click `start_pet.bat`.

| Do this | What happens |
|---|---|
| Click | She reacts. Click too often and she gets annoyed |
| Double-click | Opens the chat |
| Rub the mouse over her head | Headpat |
| Drag | Moves her. Let go while moving fast to throw her |
| Right-click | Opens her bar with all the options |
| Shift + right-click | Opens a plain menu instead |
| Moon button on her bar | Closes her |

## Turn on the chat (optional)

1. Get an API key from [Google AI Studio](https://aistudio.google.com/apikey).
2. In Windows, search for **Edit environment variables for your account** and add a new variable named `GEMINI_API_KEY` with your key.
3. Double-click her and type something.

Never put your key in the code or in a file here.

**What is sent to Google, and only when you send her a message:** your message, up to 10 recent chat messages, the date and time, your reminders, the focus timer, whether she is hungry, her affection, and the facts in `memory.txt`. She cannot see your screen. Chats are not saved to disk, but facts she remembers about you are saved in `memory.txt` on your PC.

## Better voice (optional)

"Speak aloud" uses the voice built into Windows unless you add [Kokoro](https://github.com/thewh1teagle/kokoro-onnx), which sounds more natural. It runs offline, speaks English, and uses about 500 MB of memory while it is on.

1. Install the package:

   ```powershell
   py -3.13 -m pip install kokoro-onnx
   ```

2. Download these two files (about 350 MB together) into a new folder `kokoro\model`:
   - [kokoro-v1.0.onnx](https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx)
   - [voices-v1.0.bin](https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin)
3. Restart her and turn on "Speak aloud".

## Use your own avatar

Replace the PNG files and keep the same file names. They need a transparent background.

| Folder | Files | Size in pixels |
|---|---|---|
| `sprites_body` | Ten faces, `00_smile_closed.png` to `09_annoyed.png` | 848 x 970 |
| `sprites_body` | `walk_left_3.png`, `walk_right_3.png` (used for dancing) | 848 x 970 |
| `sprites_body` | `side_00.png` to `side_15.png`: walking, seen from the side, facing right | 424 x 485 |
| `sprites` | The same ten faces, head and shoulders only (shown when "Full body" is off) | 1299 x 699 |
| `sprites_peek` | `peek_stare.png`, `peek_grin.png` | 1030 x 640 |
| `sprites_sleep` | `sleeping.png`, `grumpy.png` | 1211 x 766 |

Tips:
- Keep the head in the same spot in all ten faces, or your avatar will jump when the face changes.
- The eye and head movement is tuned for Kurumi. For a different face, change the positions in `LOOKS` in `kurumi/settings.py`.
- Replace `kurumi.ico` to change the taskbar icon.
- Her name and personality are at the top of `kurumi/brain.py`.
- Her random lines are in `lines.txt`. Other lines, sizes and times are in `kurumi/settings.py`.

Restart her after every change.

## Code

`pet.pyw` starts her and the `kurumi` folder holds all the code. `kurumi/__init__.py` says what each file does. If she cannot start, the reason is written to `pet_error.log`.

## License

- **Code:** [MIT](LICENSE). Use it, change it and share it, but keep the copyright notice.
- **Kurumi herself:** her pictures, icon and character design are **not** covered by the MIT license. All rights reserved. See [ART.md](ART.md) for what is okay.
