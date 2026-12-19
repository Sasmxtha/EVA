"""Small local schedule. The stopwatch uses a monotonic clock."""
import re
import time
import json
import math
from datetime import datetime,timedelta
from pathlib import Path

WORDS = dict(zip("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split(),range(21)))
WORDS.update({"a":1,"an":1,"twenty five":25,"thirty":30,"forty":40,"forty five":45,"fifty":50,"sixty":60})
DURATION = r"(\d{1,5}|[a-z -]{1,16}?)\s*(seconds?|secs?|s|minutes?|mins?|m|hours?|hrs?|h)"
def seconds(value):
    value=value.strip().lower().replace("half an hour","30 minutes").replace("half hour","30 minutes")
    match=re.fullmatch(DURATION,value)
    if not match:
        return 0
    n,unit=match.groups()
    n=int(n) if n.isdigit() else WORDS.get(n.strip().replace("-"," "),0)
    return n*{"s":1,"m":60,"h":3600}[unit[0]]

def duration(n):
    n=max(0,math.ceil(n))
    h,r=divmod(n,3600)
    m,s=divmod(r,60)
    return f"{h:02}:{m:02}:{s:02}"

def parse(text):
    t=re.sub(r"^(?:(?:hey )?(?:eva|elara)[, ]+|please |can you )+","",text.strip(),flags=re.I).rstrip(" .!?")
    q=t.lower().replace("stop watch","stopwatch")
    if q in ("set a timer","start a timer","timer","start timer","set timer","start stopwatch","start a stopwatch","stopwatch","start the stopwatch"):
        return ("start","stopwatch",0)
    if q in ("how much time is left","time left","timer status","show timers","show reminders","list reminders","show stopwatch","focus status"):
        return ("status","",0)
    match=re.fullmatch(r"(pause|stop|resume|reset|cancel|end) (?:my |the )?(stopwatch|timer|focus(?: time| session| mode)?|reminders?)",q)
    if match:
        action,name=match.groups()
        return action,name.split()[0].rstrip("s") if name.startswith("reminder") else name.split()[0],0
    match=re.fullmatch(r"(?:(?:set|start|begin|enable) )?(?:a |my |the )?(timer|focus(?: time| session| mode)?)(?: for| of)?(?: (.+))?",q)
    if not match:
        reversed_match=re.fullmatch(r"(?:set |start )?(?:a )?(.+?) (timer|focus session)",q)
        if reversed_match:
            amount,name=reversed_match.groups()
            length=seconds(amount.replace("-"," "))
            if length:
                return "start",name.split()[0],length
    else:
        name,amount=match.groups()
        return "start",name.split()[0],seconds(amount) if amount else -1
    if q in ("save a note","take a note","create a note","new note","note"):
        return "draft","note",0
    note=re.fullmatch(r"(?:take|make|save|create) (?:a )?note(?: that| to)?[,: ]+(.+)",t,re.I)
    if note:
        return "note",note[1],0
    if q.startswith(("remind me ","set a reminder ","reminder ")):
        body=re.sub(r"^(?:remind me|set a reminder|reminder) ","",t,flags=re.I)
        match=re.fullmatch(r"(?:to )?(.+?) in (.+)",body,re.I)
        if match:
            return "remind",match[1],seconds(match[2])
        match=re.fullmatch(r"in (.+?) to (.+)",body,re.I)
        if match:
            return "remind",match[2],seconds(match[1])
        match=re.fullmatch(r"(?:to )?(.+?) at (\d{1,2})(?::(\d{2}))?\s*(am|pm)?",body,re.I)
        if match:
            label,h,m,period=match.groups()
            h,m=int(h),int(m or 0)
            if m<60 and (1<=h<=12 if period else h<24):
                if period:
                    h=h%12+12*(period.lower()=="pm")
                now=datetime.now()
                when=now.replace(hour=h,minute=m,second=0,microsecond=0)
                if when<=now:
                    when+=timedelta(days=1)
                return "remind",label,math.ceil(when.timestamp()-now.timestamp())
        return "remind","",0

class Planner:
    def __init__(self,file):
        self.file=Path(file)
        self.elapsed=0
        self.started=None
        self.tasks=[]
        self.warning=""
        if self.file.exists():
            try:
                tasks=json.loads(self.file.read_text(encoding="utf8"))
                if not isinstance(tasks,list) or any(t["kind"] not in ("timer","focus","reminder") or
                    not isinstance(t["text"],str) or not isinstance(t["due"],(float,int)) or
                    not isinstance(t.get("left",0),(float,int)) for t in tasks):
                    raise ValueError
                self.tasks=tasks
            except (ValueError,OSError,KeyError,TypeError):
                self.warning="Cannot read schedule. New timers are session only."
                self.file=None

    def save(self):
        if not self.file:
            return
        try:
            temp=self.file.with_suffix(".tmp")
            temp.write_text(json.dumps(self.tasks,ensure_ascii=False),encoding="utf8")
            temp.replace(self.file)
            self.warning=""
        except OSError:
            self.warning="Could not save schedule. Keep Eva running."

    def stopwatch(self):
        return self.elapsed+(time.monotonic()-self.started if self.started is not None else 0)

    def due(self,now):
        ready=[t for t in self.tasks if "left" not in t and t["due"]<=now]
        if ready:
            self.tasks=[t for t in self.tasks if t not in ready]
            self.save()
        return ready

    def focusing(self):
        return any(t["kind"]=="focus" and "left" not in t and t["due"]>time.time() for t in self.tasks)

    def summary(self,detail=False):
        parts=[]
        if self.started is not None or self.elapsed:
            parts.append(("Stopwatch " if self.started is not None else "Paused ")+duration(self.stopwatch()))
        for t in sorted(self.tasks,key=lambda t:t["due"]):
            name=t["kind"].capitalize()
            if detail and t["kind"]=="reminder":
                name=t["text"][:48]
            parts.append(("Paused " if "left" in t else "")+name+" "+duration(t.get("left",t["due"]-time.time())))
        if not detail and len(parts)>2:
            return "   ·   ".join(parts[:2])+f"   +{len(parts)-2}"
        return "   ·   ".join(parts)

    def apply(self,action,kind,n,default=25):
        now=time.time()
        if action=="status":
            return self.summary(True) or "No active timers or reminders."
        if kind=="stopwatch" and action!="remind":
            if action in ("start","resume"):
                if self.started is None:
                    self.started=time.monotonic()
                return "Stopwatch running."
            self.elapsed=self.stopwatch()
            self.started=None
            if action in ("reset","cancel"):
                self.elapsed=0
                return "Stopwatch reset."
            return "Stopped at "+duration(self.elapsed)
        if action in ("start","remind"):
            if n==-1 and kind=="focus":
                n=default*60
            if not 1<=n<=604800:
                return "Try 'timer for 5 minutes' or 'remind me to stretch in 10 minutes'. Maximum 7 days."
            if action=="remind":
                label=kind[:300]
                kind="reminder"
            else:
                if any(t["kind"]==kind for t in self.tasks):
                    return f"A {kind} is already set. Cancel it first to replace it."
                label="Time's up!" if kind=="timer" else "Focus complete! Take a short break."
            if len(self.tasks)>=50:
                return "Schedule full. Cancel an item first."
            self.tasks.append(dict(kind=kind,text=label,due=now+n))
            self.save()
            unit,size=next((u,s) for u,s in (("hour",3600),("minute",60),("second",1)) if n%s==0)
            return f"{kind.capitalize()} set for {n//size} {unit}{'s' if n!=size else ''}."
        items=[t for t in self.tasks if t["kind"]==kind]
        if not items:
            return "No matching schedule."
        if kind=="reminder":
            items=[min(items,key=lambda t:t["due"])]
        for t in items:
            if action=="pause":
                t.setdefault("left",max(0,t["due"]-now))
            elif action=="resume":
                if "left" in t:
                    t["due"]=now+t.pop("left")
            else:
                self.tasks.remove(t)
        self.save()
        return kind.capitalize()+" "+{"pause":"paused","resume":"resumed"}.get(action,"cancelled")+"."
