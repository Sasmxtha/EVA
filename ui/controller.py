import threading,os
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt,QRect
from config.settings import load,save
from ui.settings_window import Settings
from ui.styles import STYLE
from ui.history_window import History
from storage import history
from utils.logger import log
from ai.command_interpreter import local,interpret
from ai.answers import answer,spoken
from companion.planner import parse as schedule_command
from safety.policy import check,FOCUS
from safety.confirmation import confirm
from computer.executor import execute,HELP
from voice.speech_to_text import listen
from voice.text_to_speech import speak

class Controller:
    def setup(self):
        self.settings=load()
        self.allowed=set()
        self.busy=False
        self.listening=False
        self.stop=threading.Event()
        self.silence=threading.Event()
        self.active=""
        self.ready.connect(lambda fn: fn())
        self.menu.addAction("Start voice listening",self.microphone)
        self.voice=self.menu.addAction("Voice output",self.toggle)
        self.voice.setCheckable(True)
        self.menu.addAction("Settings",self.configure)
        self.apply_settings()

    def apply_settings(self):
        s=self.settings
        self.setFixedWidth(s["Width"])
        self.voice.setChecked(s["Voice output"])
        css=STYLE if s["Theme"]=="Midnight" else STYLE.replace("#191b29","#262626").replace("23,25,39","40,40,40")
        QApplication.instance().setStyleSheet(css)
        if not self.result.isHidden():
            self.fit_result()
        self.adjustSize()
        self.hotkey_ok=bool(self.register(s["Shortcut"]))
        if hasattr(self,"pet"):
            self.pet_tip()
        if not self.hotkey_ok:
            self.status("Error","Shortcut unavailable. Choose another in Settings.")

    def toggle(self,enabled):
        self.update_settings(self.settings | {"Voice output":enabled})
        if not enabled:
            self.silence.set()

    def update_settings(self,new):
        try:
            save(self.settings,new)
            self.settings=new
            self.companion.configure()
            if hasattr(self,"pet"):
                self.pet.configure_scenes()
            self.allowed.clear()
            self.apply_settings()
        except OSError:
            self.status("Error","Cannot save settings. Check permissions.")

    def configure(self):
        if self.busy:
            self.status("Processing","Wait for this command to finish before editing settings.")
            return
        dlg=Settings(self,self.settings)
        if dlg.exec():
            self.update_settings({k:get() for k,get in dlg.getters.items()})

    def history(self):
        try:
            db=self.settings["Save history"]
            History(self,history.recent() if db else self.entries,db).exec()
        except Exception:
            self.status("Error","Could not open history.")

    def status(self,state,message=""):
        content=state+"   ·   "+message
        self.result.setText(content[:419]+"…" if len(content)>420 else content)
        self.fit_result()
        self.result.show()
        self.adjustSize()

    def fit_result(self):
        width=self.width()-26
        height=self.result.fontMetrics().boundingRect(QRect(0,0,width,10000),
            Qt.TextWordWrap,self.result.text()).height()
        self.result.setFixedHeight(min(350,max(height,self.result.heightForWidth(width))+6))

    def run_job(self,work,done,fail):
        def task():
            try:
                result=work()
                callback=lambda: done(result)
            except Exception as exc:
                msg={FileNotFoundError:"Application or file not found.",PermissionError:"Permission denied.",
                     FileExistsError:"Already exists. No changes made.",ModuleNotFoundError:"Missing dependency. Check requirements.txt."}.get(type(exc))
                if not msg:
                    msg=str(exc) if type(exc)==ValueError else type(exc).__name__+" · Check settings and try again."
                callback=lambda: fail(msg)
            try:
                self.ready.emit(callback)
            except RuntimeError:
                pass
        threading.Thread(target=task,daemon=True).start()

    def microphone(self):
        self.reveal()
        if self.listening:
            self.stop.set()
            return
        if self.busy:
            return
        if self.field.text() and not confirm(self,"Replace this draft with your transcript?",self.field.text(),False):
            return
        self.silence.set()
        self.busy=self.listening=True
        self.field.setReadOnly(True)
        self.stop=threading.Event()
        self.mic.setText("■")
        self.mic.setStyleSheet("QPushButton#mic {background:#ff7888}")
        self.status("Listening","Click ■ to finish")
        def state(value):
            self.listening=False
            self.mic.setStyleSheet("font: 16pt 'Segoe UI Emoji'")
            self.mic.setText("🎙")
            self.status(value,"First use may download the model")
        def finish(text,error=False):
            state("Idle")
            self.busy=False
            self.field.setReadOnly(False)
            if not error:
                self.field.setText(text)
            self.status("Error" if error else "Completed",text if error else "Review and press Enter")
            self.field.setFocus()
            item=schedule_command(text) if not error else None
            if not error and (answer(text) is not None or (item and item[0] in ("start","status","remind","pause","resume"))):
                self.submit()
        self.run_job(lambda:listen(self.settings,self.stop,lambda v:self.ready.emit(lambda:state(v))),
                     finish,lambda e:finish(e,True))

    def submit(self):
        text=self.field.text().strip()
        if not text:
            return
        if self.busy:
            if text.lower()=="stop":
                self.stop.set()
                self.silence.set()
                self.field.clear()
                self.status("Processing","Stop requested")
            return
        self.field.clear()
        self.silence.set()
        self.busy=True
        self.active=text
        self.intent=""
        self.approval="none"
        self.stop=threading.Event()
        self.status("Processing",text)
        try:
            if text.lower().strip(" .!?") in ("show notes","show my notes","view notes","list notes"):
                self.intent="notes"
                self.companion.notes()
                return self.finish("Notes closed.")
            item=schedule_command(text)
            if item and item[0]!="note":
                self.intent="schedule"
                if (item[0] in ("cancel","reset","end","stop") or self.settings["Confirm every action"]):
                    if not confirm(self,"Update your schedule?",text,False):
                        return self.cancel()
                return self.finish(self.companion.handle(item))
            d=local("note "+item[1] if item else text)
            if d:
                self.plan(d)
                return
            if self.settings["Provider"]!="Offline":
                if not confirm(self,"Send this command to "+self.provider()+"?",text,False):
                    return self.cancel()
            self.run_job(lambda:interpret(text,self.settings),self.plan,self.error)
        except ValueError as e:
            self.error(str(e))

    def provider(self):
        return os.getenv("ELARA_AI_BASE_URL") or "https://api.openai.com/v1"

    def cancel(self):
        self.approval="cancelled"
        self.finish("Cancelled")

    def plan(self,d):
        if self.stop.is_set():
            return self.cancel()
        i=self.intent=d["intent"]
        t=d["target"]
        try:
            required=check(d,self.settings)
        except ValueError as e:
            return self.error(str(e))
        if required:
            action=i.replace("_"," ").capitalize()
            if i in FOCUS:
                action+=" · Switch to the intended window within 3 seconds. Input goes to the focused window."
            if i=="read_screen":
                action="Upload a primary screen image to "+self.provider()+"?"
            if i=="write_file":
                action="Write file, replacing any existing contents?"
            if i=="paste_text":
                action+=" current clipboard contents"
            if not confirm(self,action,t,i not in FOCUS|{"write_file","read_screen","read_file"} and not self.settings["Confirm every action"]):
                return self.cancel()
            self.approval="confirmed"
        if i=="stop_current_action":
            self.silence.set()
        if i=="show_help":
            return self.finish(HELP)
        if i=="answer_question":
            return self.finish(t)
        self.status("Executing","Switch windows now · 3 seconds" if i in FOCUS else self.active)
        self.run_job(lambda:execute(d,self.settings,self.approval=="confirmed",self.stop),self.finish,self.error)

    def error(self,message):
        self.failure=next((kind for kind in ("AI service unavailable","Invalid AI response",
            "Unsupported","Permission denied","Already exists","Application or file not found",
            "Missing dependency","Coordinates","Key combination","Focused window","Linked paths")
            if message.startswith(kind)),"Validation or execution error")
        self.finish(message,True)

    def finish(self,message,error=False):
        self.busy=False
        if self.intent=="copy_text" and not error and self.approval=="confirmed" and not self.stop.is_set():
            QApplication.clipboard().setText(message)
            message="Copied"
        state="Error" if error else "Completed"
        self.entries.append(self.active+"\n"+message)
        self.entries=self.entries[-200:]
        log(self.intent,state,self.approval,self.failure if error else "")
        if self.settings["Save history"]:
            try:
                history.record(self.active,self.intent,"" if error else message,message if error else "")
            except Exception:
                message+=" · History unavailable"
        self.status(state,message)
        if (self.settings["Voice output"] or self.intent=="speak_response") and self.intent!="stop_current_action" and message!="Cancelled":
            self.silence.set()
            event=self.silence=threading.Event()
            self.quiet.show()
            def ended(err=None):
                if self.silence is event:
                    self.quiet.hide()
                    if err:
                        self.status("Error","Speech unavailable · "+message)
            phrase=spoken(self.intent,message,error)
            self.run_job(lambda:speak(phrase,self.settings,event),ended,ended)
