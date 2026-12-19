import json, os, sys, subprocess
from utils.paths import ROOT, DATA
try:
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except ImportError:
    pass

PATH = DATA / "settings.json"
SHARE = "Allow screen images to be sent to the AI provider"
DEFAULTS = {"Provider":"Offline","Model":os.getenv("ELARA_AI_MODEL") or "gpt-4o-mini",
    "Drink water reminders":True,"Water interval (minutes)":30,"Focus minutes":25,
    "Rest reminders":True,"Rest interval (minutes)":45,"Random kitty activities":True,
    "YouTube breaks":True,"YouTube minutes":30,
    "Whisper":os.getenv("ELARA_WHISPER_MODEL") or "base","Microphone":"Default",
    "Silence seconds":2,"Voice output":True,"Words per minute":175,"Volume":85,
    "Theme":"Midnight","Width":500,"Shortcut":"Ctrl+Space","Confirm every action":False,
    SHARE:False,"Save history":False,"Start with Windows":False}

def load():
    try:
        return DEFAULTS | json.loads(PATH.read_text())
    except (OSError,ValueError):
        return DEFAULTS.copy()

def save(old,new):
    import winreg
    if old["Start with Windows"] != new["Start with Windows"]:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER,r"Software\Microsoft\Windows\CurrentVersion\Run") as key:
            if new["Start with Windows"]:
                args = [sys.executable] if getattr(sys,"frozen",False) else [str(ROOTPY()),str(ROOT/"main.py")]
                winreg.SetValueEx(key,"Elara",0,winreg.REG_SZ,subprocess.list2cmdline(args))
            else:
                try:
                    winreg.DeleteValue(key,"Elara")
                except FileNotFoundError:
                    pass
    PATH.write_text(json.dumps(new))

def ROOTPY():
    from pathlib import Path
    return Path(sys.executable).with_name("pythonw.exe")
