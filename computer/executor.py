import os,subprocess,uuid,ctypes
from urllib.parse import quote_plus
from pathlib import Path
from safety.policy import check,path,url,APPS,FOCUS,FILES
from computer.screen_capture import capture
from computer.keyboard_control import send
from computer.mouse_control import move

HELP = ("Set a timer · Timer for 5 minutes · Focus for 25 minutes · Remind me to stretch in 10 minutes · Show timers · What time is it? · Today's date · 12 times 4 · Free disk space · Open Notepad · Type hello · Press Ctrl+C · Screenshot · Note buy milk · "
        "List files · Search astronomy · Open YouTube · Say hello · Stop")

def launch(name):
    exe=Path(os.environ["SystemRoot"])/"System32"/APPS[name.lower()]
    subprocess.Popen([str(exe)])

def execute(d,s,approved,stop):
    if check(d,s) and not approved:
        raise PermissionError("Confirmation required")
    i,t=d["intent"],d["target"]
    if stop.is_set():
        return "Cancelled"
    if i=="show_help":
        return HELP
    if i=="stop_current_action":
        return "Stopped"
    if i=="open_application":
        launch(t)
        return "Launched "+t
    if i in ("open_url","search_web"):
        os.startfile(url(t if i=="open_url" else "https://www.google.com/search?q="+quote_plus(t)))
        return "Opened browser"
    if i in ("read_screen","take_screenshot"):
        return capture(s,i=="read_screen")
    if i=="list_files":
        return str(FILES)+"\n"+(", ".join(p.name for p in FILES.iterdir()) or "Empty")
    if i=="take_note":
        from storage.notebook import append
        p=path("Note-"+uuid.uuid4().hex+".txt")
        append(t,p.parent.parent if p.parent==FILES else p.parent)
        with p.open("x",encoding="utf8") as f:
            f.write(t)
        return str(p)
    if i=="create_folder":
        path(t).mkdir()
        return str(path(t))
    if i=="create_file":
        path(t).touch(exist_ok=False)
        return str(path(t))
    if i=="write_file":
        name,sep,body=t.partition("|")
        if not sep:
            raise ValueError("Use write file name.txt | content")
        p=path(name.strip())
        p.write_text(body.lstrip(),encoding="utf8")
        return str(p)
    if i=="read_file":
        with path(t).open(encoding="utf8") as f:
            return f.read(4000)
    if i in ("copy_text","speak_response","answer_question"):
        return t
    if i in FOCUS:
        combined=i=="type_text" and t.startswith("@Notepad:")
        if combined:
            launch("notepad")
            t=t[9:]
        if stop.wait(3):
            return "Cancelled"
        if combined or i=="close_application":
            user=ctypes.windll.user32
            hwnd=user.GetForegroundWindow()
            title=ctypes.create_unicode_buffer(512)
            user.GetWindowTextW(hwnd,title,512)
            name="notepad" if combined else t.lower()
            if name not in APPS or title.value.lower().split(" - ")[-1]!=name:
                raise ValueError("Focused window title does not match "+name)
            if i=="close_application":
                user.PostMessageW(hwnd,16,0,0)
                return "Close requested"
        if i in ("move_mouse","click_coordinates"):
            move(i,t)
        else:
            send(i,t)
        return "Done"
    raise ValueError("Unsupported command")
