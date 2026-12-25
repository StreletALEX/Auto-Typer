"""Windows 10/11 auto typer. Run with Python 3."""
import ctypes as c
from ctypes import wintypes as w
import tkinter as tk
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText
import time
import random

u = c.WinDLL("user32", use_last_error=True)
u.GetForegroundWindow.restype = w.HWND
u.GetAncestor.argtypes = [w.HWND, w.UINT]
u.GetAncestor.restype = w.HWND
def interval(wpm):
    return 60 / (wpm * 5)

class Keyboard(c.Structure):
    _fields_ = [('vk', w.WORD), ('scan', w.WORD), ('flags', w.DWORD),
                ('time', w.DWORD), ('extra', c.c_size_t)]

class Payload(c.Union):
    _fields_ = [('key', Keyboard), ('padding', c.c_byte * (32 if c.sizeof(c.c_void_p)==8 else 24))]

class Input(c.Structure):
    _fields_ = [('kind', w.DWORD), ('data', Payload)]

def events(ch):
    raw = ch.encode('utf-16-le')
    for i in range(0, len(raw), 2):
        unit = int.from_bytes(raw[i:i+2], 'little')
        vk, scan, flag = (13, 0, 0) if ch == '\n' else (0, unit, 4)
        for up in (0, 2):
            yield Input(1, Payload(key=Keyboard(vk, scan, flag | up, 0, 0)))

u.GetKeyboardLayout.restype = c.c_void_p
u.VkKeyScanExW.argtypes = [c.c_wchar, c.c_void_p]
u.VkKeyScanExW.restype = c.c_short
u.GetWindowThreadProcessId.argtypes = [w.HWND, c.c_void_p]
u.GetAsyncKeyState.restype = c.c_short

def strokes(ch):
    thread = u.GetWindowThreadProcessId(u.GetForegroundWindow(), None)
    code = u.VkKeyScanExW(ch, u.GetKeyboardLayout(thread))
    if code < 0 or code >> 8 > 1 or code == 48:
        yield from events(ch)
        return
    vk = code & 255
    shift = bool(code & 256)
    if 65 <= vk <= 90 and u.GetKeyState(20) & 1:
        shift = not shift
    def key(k, flag):
        return Input(1, Payload(key=Keyboard(k, u.MapVirtualKeyW(k, 0), flag, 0, 0)))
    if shift:
        yield key(16, 0)
    yield key(vk, 0)
    yield key(vk, 2)
    if shift:
        yield key(16, 2)

def send(ch):
    keys = list(strokes(ch))
    batch = (Input * len(keys))(*keys)
    return u.SendInput(len(keys), batch, c.sizeof(Input)) == len(keys)

def character_plan(ch, base, variation, amount, skip, duplicate, random_amount=False):
    """Return the number of strokes and seconds per stroke."""
    if random.random() * 100 < variation:
        if random_amount:
            amount = random.randint(1, amount)
        base = max(1, min(300, base + random.choice((-amount, amount))))
    copies = 1
    if ch != '\n':
        if random.random() * 100 < skip:
            copies = 0
        elif random.random() * 100 < duplicate:
            copies = 2
    return copies, interval(base)


def main():
    root = tk.Tk()
    speed = tk.IntVar(root, 140)
    def change_speed(value):
        root.title(f'Auto Typer | {speed.get()} WPM')
    change_speed(None)
    frame = ttk.Frame(root, padding=16)
    frame.pack(fill='both', expand=True)
    ttk.Label(frame, text='Click Arm, then click the search bar. Press 0 to pause or resume.').pack(anchor='w')
    box = ScrolledText(frame, width=62, height=12, wrap='word', font=('Segoe UI', 11))
    box.insert('1.0', 'some text')
    box.pack(fill='both', expand=True, pady=10)
    status = tk.StringVar(value='Each line break presses Enter. Tabs become four spaces.')
    ttk.Label(frame, textvariable=status).pack(anchor='w')
    waiting = clicked = False
    armed = False
    target = None
    pos = 0
    source = ''
    due = 0
    hwnd = root.winfo_id()
    own = u.GetAncestor(hwnd, 2)
    # Receive WM_HOTKEY through the text widget's native window.
    hwnd = box.winfo_id()
    proc = c.WINFUNCTYPE(c.c_ssize_t, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
    setter = getattr(u, 'SetWindowLongPtrW' if c.sizeof(c.c_void_p)==8 else 'SetWindowLongW')
    setter.argtypes = [w.HWND, c.c_int, c.c_void_p]
    setter.restype = c.c_void_p
    u.CallWindowProcW.argtypes = [c.c_void_p, w.HWND, w.UINT, w.WPARAM, w.LPARAM]
    u.CallWindowProcW.restype = c.c_ssize_t
    u.RegisterHotKey.argtypes = [w.HWND, c.c_int, w.UINT, w.UINT]
    u.UnregisterHotKey.argtypes = [w.HWND, c.c_int]

    def disarm(message='Stopped. Edit text or arm again to restart.'):
        nonlocal armed, target
        if armed:
            for k in (48, 96):
                u.UnregisterHotKey(hwnd, k)
        armed = False
        target = None
        box.configure(state='normal')
        button.configure(text='Arm')
        status.set(message)

    repeat_delay = None

    def arm():
        nonlocal repeat_delay
        nonlocal source, pos, armed, waiting, clicked
        if armed:
            disarm()
            return
        source = box.get('1.0', 'end-1c').replace('\r\n','\n').replace('\r','\n').replace('\t','    ')
        if not source:
            status.set('Enter some text first.')
            return
        repeat_delay = None
        armed = True
        for k in (48, 96):
            if not u.RegisterHotKey(hwnd, k, 0x4000, k):
                disarm('A zero key is in use by another app. Free it and try again.')
                return
        pos = 0
        box.configure(state='disabled')
        button.configure(text='Disarm and reset')
        waiting, clicked = True, False
        status.set('The next click in another window starts typing.')

    def toggle():
        nonlocal target, due, waiting
        if not armed:
            return
        if target:
            target = None
            status.set(f'Paused at {pos}/{len(source)}. Press 0 to resume.')
            return
        active = u.GetForegroundWindow()
        if active and active != own:
            waiting = False
            target = active
            due = time.monotonic()
            status.set('Typing. Press 0 to pause.')

    @proc
    def handler(h, msg, wp, lp):
        if msg == 0x312 and wp in (48, 96):
            root.after_idle(toggle)
            return 0
        return u.CallWindowProcW(previous, h, msg, wp, lp)

    def tick():
        nonlocal pos, due, clicked, repeat_delay
        if armed and waiting:
            if u.GetAsyncKeyState(1) < 0:
                clicked = True
            elif clicked:
                clicked = False
                toggle()
                due = time.monotonic() + 0.3
        if target:
            if u.GetForegroundWindow() != target:
                toggle()
            elif time.monotonic() >= due:
                if repeat_delay is None:
                    variation, skip, duplicate = [
                        rate.get() if enabled.get() else 0
                        for enabled, rate in options
                    ]
                    copies, delay = character_plan(
                        source[pos], speed.get(), variation, amount.get(), skip, duplicate, random_amount.get())
                else:
                    copies, delay = 1, repeat_delay
                if copies and not send(source[pos]):
                    disarm('Windows blocked typing. Check the destination app.')
                else:
                    repeat_delay = delay if copies == 2 else None
                    if repeat_delay is None:
                        pos += 1
                    due = max(due + delay, time.monotonic() + delay / 2)
                    if pos == len(source):
                        disarm('Finished. Press Arm to use again.')
        root.after(10, tick)

    def close():
        disarm()
        setter(hwnd, -4, previous)
        root.destroy()

    slider = tk.Scale(frame, label='Typing speed (words per minute)', from_=1, to=300,
                      orient='horizontal', variable=speed, command=change_speed,
                      resolution=1, highlightthickness=0)
    slider.pack(fill='x', pady=(8, 0))
    bar = ttk.Frame(frame)
    bar.pack(fill='x', pady=(12, 0))
    button = ttk.Button(bar, text='Arm', command=arm)
    button.pack(side='left')
    panel = ttk.LabelFrame(frame, text='Per-character settings', padding=10)

    def show_settings():
        if panel.winfo_manager():
            panel.pack_forget()
        else:
            panel.pack(fill='x', pady=(12, 0))

    ttk.Button(bar, text='Settings', command=show_settings).pack(side='right')
    options = []
    amount = tk.IntVar(root, 20)
    random_amount = tk.BooleanVar(root, False)
    ttk.Checkbutton(panel, text='Use a random change from 1 WPM to the amount above',
                    variable=random_amount).grid(row=2, column=0, columnspan=3, sticky='w', pady=5)
    panel.columnconfigure(1, weight=1)
    for row, label in enumerate(('Randomize speed', 'Skip character', 'Duplicate character')):
        enabled = tk.BooleanVar(root, False)
        rate = tk.IntVar(root, 5)
        options.append((enabled, rate))
        ttk.Checkbutton(panel, text=label, variable=enabled).grid(row=(0, 3, 4)[row], column=0, sticky='w')
        tk.Scale(panel, from_=0, to=100, orient='horizontal', variable=rate,
                 highlightthickness=0).grid(row=(0, 3, 4)[row], column=1, sticky='ew')
        ttk.Label(panel, text='% chance').grid(row=(0, 3, 4)[row], column=2, padx=6)
    ttk.Label(panel, text='Speed change (+/-)').grid(row=1, column=0, sticky='w')
    tk.Scale(panel, from_=1, to=299, orient='horizontal', variable=amount,
             highlightthickness=0).grid(row=1, column=1, sticky='ew')
    ttk.Label(panel, text='WPM').grid(row=1, column=2)
    ttk.Label(panel, text='Skip takes priority over duplicate. Line breaks always type once.').grid(
        row=5, column=0, columnspan=3, sticky='w', pady=(10, 0))
    previous = setter(hwnd, -4, c.cast(handler, c.c_void_p))
    if not previous:
        raise c.WinError(c.get_last_error())
    root.protocol('WM_DELETE_WINDOW', close)
    box.focus_set()
    tick()
    root.mainloop()

if __name__ == '__main__':
    main()
