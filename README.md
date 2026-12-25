# Auto Typer

A Windows desktop app that types text into the active application using keyboard events. It leaves the clipboard unchanged.

## Run

On Windows 10 or 11 with Python 3 and Tkinter installed, run `py auto_typer.py`.

1. Replace the sample **some text** with your own text.
2. Select a speed from 1 to 300 words per minute. The default is 140 WPM, calculated using five characters per word.
3. Click **Arm**, then click the destination text field. The next click in another window starts typing.
4. Press **0** to pause or resume. Both the number row and numeric keypad work while armed. Click **Disarm and reset** to edit or restart.

Switching windows pauses typing. Each line break presses Enter, which can submit a form or send a message. Tabs become four spaces.

## Settings

Click Settings to show or hide the controls. Each option starts unchecked with a 5% chance. Changes apply to subsequent characters for this session.

- **Randomize speed** adds or subtracts the selected WPM amount with equal probability when triggered. Speed stays within 1 to 300 WPM and returns to the base setting for the next draw.
- **Skip character** omits a character.
- **Duplicate character** types a retained character twice at the selected pace.

Skip is checked first. Spaces are included, while line breaks always type once.
Enable the random change checkbox under Randomize speed to draw a whole number from 1 through the selected WPM amount each time a speed change occurs. Leave it unchecked for a fixed amount.
