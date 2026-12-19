"""Small offline answers with no computer actions."""
import operator
import re
import shutil
from datetime import datetime, timedelta
from decimal import Decimal
from utils.paths import DATA

OPS = {"+":operator.add, "plus":operator.add, "-":operator.sub, "minus":operator.sub,
       "*":operator.mul, "times":operator.mul, "multiplied by":operator.mul, "x":operator.mul,
       "/":operator.truediv, "divided by":operator.truediv, "over":operator.truediv}

def answer(text, now=None):
    q = " ".join(text.lower().replace("’","'").split()).strip(" .!?")
    q = re.sub(r"^(?:(?:hey|hi|hello) )?(?:eva|elara|alara|ellara)[, ]+", "", q)
    q = re.sub(r"^(?:please |(?:can|could|would) you |tell me |give me |please tell me )+", "", q)
    q = re.sub(r"[, ]+please$", "", q)
    q = re.sub(r"^(?:what is|what's|whats|what|how much is) (?:the )?", "", q)
    q = re.sub(r"^(?:the |current )+", "", q)
    q = re.sub(r" (?:right now|now)$", "", q)
    now = now or datetime.now()
    if q in ("time","time is it","time it is","time is it here","time and date","date and time",
             "time is it in my location","local time","time is it today"):
        result = f"It's {now.hour%12 or 12}:{now.minute:02d} {'AM' if now.hour<12 else 'PM'}"
        if "date" in q:
            result += f" on {now:%A, %B} {now.day}, {now.year}"
        return result+"."
    if q in ("day","day is it","day is it today","day is today","day of the week is it",
             "date","today's date","date today","date is it","date is it today","today",
             "todays date","tomorrow","tomorrow's date","day is tomorrow","yesterday"):
        delta = 1 if "tomorrow" in q else -1 if q=="yesterday" else 0
        date = now + timedelta(days=delta)
        lead = {0:"Today is",1:"Tomorrow is",-1:"Yesterday was"}[delta]
        return f"{lead} {date:%A, %B} {date.day}, {date.year}."
    if q in ("hi","hello","hey","eva","hey eva","hi eva","hello eva","hey elara","hello elara","hi elara","good morning","good evening","good afternoon"):
        return "Hello! I'm Eva. What can I help you with?"
    if q in ("your name","who are you","how are you","are you there"):
        return "I'm Eva, your desktop assistant. I'm ready to help."
    if q in ("thanks","thank you"):
        return "You're welcome!"
    if q in ("free disk space","disk space","how much disk space is left","how much free space do i have"):
        return f"You have {shutil.disk_usage(DATA).free / (1024**3):.1f} gigabytes free on your Windows profile drive."
    q = q.removeprefix("calculate ")
    number = r"(-?\d{1,12}(?:\.\d{1,6})?)"
    match = re.fullmatch(number+r"\s*("+"|".join(map(re.escape,OPS))+r")\s*"+number,q)
    if match:
        a,op,b = match.groups()
        try:
            result = OPS[op](Decimal(a),Decimal(b))
        except ArithmeticError:
            return "You can't divide by zero."
        return "The answer is "+format(result.normalize(),"f")+"."
    return None

def spoken(intent,message,error=False):
    if error:
        return message
    return {"take_screenshot":"I've saved your screenshot.", "take_note":"I've saved your note.",
            "create_file":"I've created your file.", "create_folder":"I've created your folder.",
            "write_file":"I've saved the file.", "list_files":"I've listed your files on screen.",
            "read_file":"Your file is on screen.", "show_help":"You can ask me the time or date, do math, open apps, take notes, or search the web.",
            "search_web":"I've opened your search in the browser.", "open_url":"I've opened the website.",
            "copy_text":"Copied to the clipboard.", "paste_text":"Pasted.", "type_text":"I've typed the text."}.get(intent,message)
