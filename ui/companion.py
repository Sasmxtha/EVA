from ui.scenes import paint_cloud,position_cloud
import time
from PySide6.QtCore import Qt,QTimer,QPointF
from PySide6.QtGui import QIcon,QPixmap,QPainter,QColor,QPen,QPolygonF
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QApplication,QDialog,QTextEdit
from companion.planner import Planner,parse
from companion.youtube import Watch,foreground,probe
from utils.paths import DATA,FILES
from safety.policy import path

def kitty(focused=False):
    pix=QPixmap(96,96)
    pix.fill(Qt.transparent)
    p=QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#ffe3af" if focused else "#cdbaff"))
    p.drawRoundedRect(1,1,94,94,29,29)
    p.setBrush(QColor("#28213e"))
    p.drawPolygon(QPolygonF([QPointF(x,y) for x,y in [(15,47),(17,17),(38,31),(58,31),(79,17),(81,47)]]))
    p.drawRoundedRect(15,32,66,46,22,22)
    for x in (33,63):
        p.setPen(QPen(QColor("#a9ffe8"),5,Qt.SolidLine,Qt.RoundCap))
        p.drawLine(x-3,52,x+3,52) if focused else p.drawLine(x,48,x,55)
    p.setPen(QPen(QColor("#ffb9cd"),4,Qt.SolidLine,Qt.RoundCap))
    p.drawLine(44,60,48,63)
    p.drawLine(48,63,52,60)
    p.end()
    return QIcon(pix)

class Toast(QWidget):
    def __init__(self,buddy):
        super().__init__(None,Qt.Tool|Qt.FramelessWindowHint|Qt.WindowStaysOnTopHint|Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedWidth(326)
        self.buddy=buddy
        self.tail=163
        self.below=False
        self.youtube=None
        self.setStyleSheet("""
            QLabel, QPushButton {background:transparent; color:#153e5c; border:none; font:15px 'Segoe UI'}
            QPushButton {color:#115584; font:bold 13px 'Segoe UI'; padding:3px}
            QPushButton:hover {text-decoration:underline; color:#00355f}
        """)
        box=QVBoxLayout(self)
        box.setContentsMargins(47,28,47,46)
        box.setSpacing(4)
        self.heading=QLabel()
        self.heading.setStyleSheet("font:bold 16px 'Segoe UI'")
        self.body=QLabel()
        for label in (self.heading,self.body):
            label.setTextFormat(Qt.PlainText)
            label.setAlignment(Qt.AlignCenter)
            label.setWordWrap(True)
            label.setFixedWidth(232)
            box.addWidget(label)
        self.close_tab=QPushButton("Close YouTube tab")
        self.close_tab.clicked.connect(self.close_video)
        box.addWidget(self.close_tab)
        self.close_tab.hide()
        row=QHBoxLayout()
        box.addLayout(row)
        for title,callback in (("Snooze 5 min",self.snooze),("Got it",buddy.dismiss)):
            b=QPushButton(title)
            b.clicked.connect(callback)
            row.addWidget(b)

    def close_video(self):
        from companion.youtube import close_matching
        if self.youtube and close_matching(self.youtube):
            self.buddy.dismiss()
        else:
            self.close_tab.setText("Return to the same video and retry")

    def snooze(self):
        result=self.buddy.schedule.apply("remind",self.body.text(),300)
        if not result.startswith("Reminder set"):
            self.heading.setText("Schedule full · Can't snooze")
            return
        self.buddy.refresh()
        self.buddy.dismiss()

    def display(self,title,body):
        self.youtube=self.buddy.video_targets.get((title,body))
        self.close_tab.setText("Close YouTube tab")
        self.close_tab.setVisible(bool(self.youtube))
        self.heading.setText(title)
        self.body.setText(body)
        self.body.ensurePolished()
        self.body.setFixedHeight(self.body.heightForWidth(232)+6)
        self.adjustSize()
        if hasattr(self.buddy.w,"pet"):
            self.buddy.w.pet.visit(self)
        else:
            screen=QApplication.primaryScreen().availableGeometry()
            self.move(screen.right()-self.width()-18,screen.bottom()-self.height()-18)
        self.show()
        QApplication.beep()

    def place(self,pet):
        position_cloud(self,pet)
        self.layout().setContentsMargins(47,52 if self.below else 28,47,22 if self.below else 46)

    def paintEvent(self,event):
        paint_cloud(self)

class Companion:
    def __init__(self,w,stack,logo):
        self.w=w
        self.icons=[kitty(),kitty(True)]
        self.logo=logo
        logo.setText("")
        logo.setStyleSheet("padding:0; background:transparent")
        logo.setIconSize(logo.size())
        logo.setToolTip("Eva · Timers, notes and settings")
        self.schedule=Planner(DATA/"schedule.json")
        self.watch=Watch()
        self.checking=False
        self.closed=False
        self.pending=[]
        self.video_targets={}
        self.toast=Toast(self)
        self.strip=QLabel()
        self.strip.setStyleSheet("color:#86e5d7; font: 10pt 'Consolas'")
        stack.addWidget(self.strip)
        self.clock=QTimer(w)
        self.clock.setTimerType(Qt.PreciseTimer)
        self.clock.setSingleShot(True)
        self.clock.timeout.connect(self.refresh)
        self.water=QTimer(w)
        self.water.timeout.connect(lambda:self.notify("Water break","Time for a glass of water. Take a moment to stretch, too."))
        self.check=QTimer(w)
        self.check.setInterval(15000)
        self.check.timeout.connect(self.monitor)
        menu=w.menu.addMenu("Kitty · Focus and reminders")
        menu.addAction("View notes",self.notes)
        for label,text in [("Start or resume stopwatch","start stopwatch"),("Pause stopwatch","pause stopwatch"),
                ("Reset stopwatch","reset stopwatch"),("Start focus","start focus"),("End focus","end focus"),
                ("Show timers and reminders","show timers"),("Cancel timer","cancel timer"),
                ("Cancel next reminder","cancel reminder")]:
            menu.addAction(label,lambda checked=False,t=text:self.issue(t))
        for label,text in [("New timer…","timer for "),("New reminder…","remind me to "),("New note…","note ")]:
            menu.addAction(label,lambda checked=False,t=text:self.draft(t))
        self.configure()
        if self.schedule.warning:
            self.notify("Schedule",self.schedule.warning)

    def notes(self):
        dialog=QDialog(self.w)
        dialog.setWindowTitle("Eva · Recent notes")
        dialog.resize(430,370)
        layout=QVBoxLayout(dialog)
        view=QTextEdit(readOnly=True)
        layout.addWidget(view)
        notes=[]
        try:
            recent=sorted(FILES.glob("Note-*.txt"),key=lambda p:p.lstat().st_mtime,reverse=True)
            for file in recent[:30]:
                with path(file.name).open(encoding="utf8") as f:
                    notes.append(time.strftime("%d %b  %H:%M",time.localtime(file.stat().st_mtime))+"\n"+f.read(4000))
        except (OSError,ValueError):
            notes.append("Some notes could not be read.")
        view.setPlainText("\n\n".join(notes) or "Try typing ‘note buy milk’ to save your first note.")
        dialog.exec()

    def draft(self,text):
        self.w.reveal()
        if not self.w.field.text():
            self.w.field.setText(text)
        else:
            self.w.status("Draft","Finish your current command first.")

    def issue(self,text):
        if self.w.busy or self.w.field.text():
            self.w.reveal()
            self.w.status("Draft","Finish your current command first.")
            return
        self.w.field.setText(text)
        self.w.submit()

    def configure(self):
        s=self.w.settings
        if s["Drink water reminders"]:
            interval=s["Water interval (minutes)"]*60000
            if not self.water.isActive() or interval!=self.water.interval():
                self.water.start(interval)
        else:
            self.water.stop()
        if s["YouTube breaks"]:
            self.check.start()
        else:
            self.check.stop()
            self.watch=Watch()
        self.refresh()

    def handle(self,item):
        action,kind,n=item
        if action=="draft":
            self.draft("note ")
            return "Type your note and press Enter."
        result=self.schedule.apply(action,kind,n,self.w.settings["Focus minutes"])
        self.refresh()
        return (result+" "+self.schedule.warning).strip()

    def refresh(self):
        if self.closed:
            return
        now=time.time()
        for task in self.schedule.due(now):
            self.notify(task["kind"].capitalize(),task["text"])
        self.logo.setIcon(self.icons[int(self.schedule.focusing())])
        summary=self.schedule.summary()
        self.strip.setText(summary)
        self.strip.setVisible(bool(summary))
        if self.w.isVisible():
            self.w.adjustSize()
        self.clock.stop()
        dates=[t["due"] for t in self.schedule.tasks if "left" not in t]
        clock_visible=hasattr(self.w,"pet") and self.w.pet.update_clocks()
        if (self.w.isVisible() or clock_visible) and (dates or self.schedule.started is not None):
            self.clock.start(1000)
        elif dates:
            self.clock.start(max(100,min(60000,int((min(dates)-now)*1000))))

    def notify(self,title,body,video=None):
        if (title,body) not in self.pending:
            if video:
                self.video_targets[(title,body)]=video
            self.pending.append((title,body))
            if len(self.pending)==1:
                self.toast.display(title,body)

    def dismiss(self):
        self.toast.hide()
        if self.pending:
            self.video_targets.pop(self.pending.pop(0),None)
        if self.pending:
            self.toast.display(*self.pending[0])

    def monitor(self):
        if self.checking or self.closed:
            return
        tab=foreground()
        now=time.monotonic()
        if not tab:
            self.watch.count("idle",now)
            return
        self.checking=True
        def should_pause():
            return not self.closed and self.w.settings["YouTube breaks"] and self.watch.reached(
                self.w.settings["YouTube minutes"],self.schedule.focusing(),time.monotonic())
        def result(state):
            self.checking=False
            if self.closed or not self.w.settings["YouTube breaks"]:
                return
            self.watch.count(state,now)
            if state=="paused" or (state in ("blocked","unknown") and should_pause()):
                if now>=self.watch.next_notice:
                    text="I paused YouTube." if state=="paused" else "I couldn't safely pause this video. Please pause it."
                    from companion.youtube import video_target
                    self.notify("Focus time" if self.schedule.focusing() else "Screen break",
                        text+(" Let's get back to your task." if self.schedule.focusing() else " Give your eyes a rest."),
                        video_target(tab) if state=="paused" else None)
                    self.watch.next_notice=now+300
                self.watch.total=0
        self.w.run_job(lambda:probe(tab,should_pause),result,lambda _:result("unknown"))

    def close(self):
        self.closed=True
        for timer in (self.clock,self.water,self.check):
            timer.stop()
        self.toast.close()
