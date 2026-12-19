def move(i,t):
    import pyautogui as gui
    x,y=map(int,t.replace(","," ").split())
    if not gui.onScreen(x,y):
        raise ValueError("Coordinates are outside the primary screen.")
    (gui.click if i=="click_coordinates" else gui.moveTo)(x,y)
