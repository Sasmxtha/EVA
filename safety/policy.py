import re
from urllib.parse import urlsplit
from pathlib import PureWindowsPath
from utils.paths import FILES
from ai.schemas import validate
from config.settings import SHARE

APPS={"notepad":"notepad.exe","calculator":"calc.exe","paint":"mspaint.exe"}
FOCUS={"close_application","press_key","press_hotkey","paste_text","type_text","click_coordinates","move_mouse"}
SAFE={"show_help","stop_current_action","take_screenshot","list_files","open_application","take_note","create_file","create_folder"}

def path(name):
    # Flat, inert text storage only. Reject device names, alternate streams and links.
    if not re.fullmatch(r"[\w -]{1,100}(?:\.(?:txt|md))?",name,re.I) or PureWindowsPath(name).is_reserved() or name.endswith(" "):
        raise ValueError("Use a simple name with optional .txt or .md inside Elara Files.")
    p=FILES/name
    if p.is_symlink() or p.resolve().parent!=FILES.resolve() or (p.exists() and p.stat().st_nlink>1 and p.is_file()):
        raise ValueError("Linked paths are blocked.")
    return p

def url(value):
    u=urlsplit(value)
    if (u.scheme not in ("https","http") or not u.hostname or u.username is not None
        or re.search(r"[\s\\\"<>\x00-\x1f]",value) or u.port==0):
        raise ValueError("Use a valid HTTP or HTTPS address without credentials.")
    return value

def check(d,s):
    validate(d)
    i,t=d["intent"],d["target"]
    if i=="open_application" and t.lower() not in APPS:
        raise ValueError("Allowed apps are Notepad, Calculator and Paint.")
    if i=="open_url":
        url(t)
    if i=="read_screen" and (not s[SHARE] or s["Provider"]=="Offline"):
        raise ValueError("Select a provider and enable screen sharing in Settings first.")
    if i in {"create_folder","create_file","read_file","write_file"}:
        path(t.partition("|")[0].strip() if i=="write_file" else t)
    if i=="answer_question":
        return False  # Display and speak only. Never dispatch the reply as a command.
    return i not in SAFE or s["Confirm every action"] or d["requires_confirmation"] or d["risk_level"]!="low"
