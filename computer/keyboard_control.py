def send(i,t):
    import pyautogui as gui
    keys=t.lower().split("+")
    if i=="type_text":
        if not t.isascii() or not t.isprintable():
            raise ValueError("Use printable English text or Copy for Unicode.")
        gui.write(t)
    elif i=="paste_text":
        gui.hotkey("ctrl","v")
    elif i=="press_hotkey" and t.lower() in ("ctrl+c","ctrl+v","ctrl+a","ctrl+z","ctrl+s","ctrl+f"):
        gui.hotkey(*keys)
    elif i=="press_key" and t.lower() in "enter space tab left right up down esc backspace home end".split():
        gui.press(t.lower())
    else:
        raise ValueError("Key combination not allowed.")
