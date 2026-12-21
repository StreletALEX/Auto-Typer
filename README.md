# Auto Typer

A Windows desktop app that types text into the active application using keyboard events. It leaves the clipboard unchanged.

## Run

On Windows 10 or 11 with Python 3 and Tkinter installed, run `py auto_typer.py`.

1. Replace the sample **some text** with your own text.
2. Select a speed from 1 to 300 words per minute. The default is 140 WPM, calculated using five characters per word.
3. Click **Arm**, then click the destination text field. The next click in another window starts typing.
4. Press **0** to pause or resume. Both the number row and numeric keypad work while armed. Click **Disarm and reset** to edit or restart.

Switching windows pauses typing. Each line break presses Enter, which can submit a form or send a message. Tabs become four spaces.
