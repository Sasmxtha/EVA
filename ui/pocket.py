import os
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QLabel,QPlainTextEdit,
                              QPushButton,QSpinBox,QApplication)
from PySide6.QtCore import Qt,QPoint
from PySide6.QtGui import QShortcut
from storage import notebook
from companion.planner import duration
import time

class Pocket(QDialog):
    def __init__(self,pet):
        super().__init__(None,Qt.Tool|Qt.WindowStaysOnTopHint)
        self.pet=pet
        self.buddy=pet.owner.companion
        self.setWindowTitle("Eva  ·  Notes & time")
        self.setFixedWidth(372)
        layout=QVBoxLayout(self)
        layout.setSpacing(9)
        layout.setContentsMargins(16,14,16,16)
        self.setStyleSheet("""
        QPlainTextEdit {border:1px solid #45445c;border-radius:8px;background:#12131f;padding:7px}
        QSpinBox {min-height:30px}
        QPushButton {padding:7px 10px}
        QPushButton#primary {background:#93e6d0;color:#16232d;font-weight:600}
        QLabel#clock {font: bold 14pt Consolas;color:#cabaff}
        """)
        layout.addWidget(QLabel("Quick note"))
        self.editor=QPlainTextEdit(placeholderText="Write a note…   Ctrl+Enter to save")
        self.editor.setFixedHeight(104)
        layout.addWidget(self.editor)
        def row():
            r=QHBoxLayout()
            layout.addLayout(r)
            return r
        def button(r,text,fn,primary=False):
            b=QPushButton(text,objectName="primary" if primary else "")
            b.setAutoDefault(False)
            b.clicked.connect(fn)
            r.addWidget(b)
            return b
        r=row()
        self.save_btn=button(r,"Save to Word",self.save_note,True)
        button(r,"Open notebook",self.open_book)
        self.info=QLabel("Each note includes the local date and time.",wordWrap=True)
        layout.addWidget(self.info)
        QShortcut("Ctrl+Return",self,activated=self.save_note)
        QShortcut("Ctrl+Enter",self,activated=self.save_note)
        r=row()
        r.addWidget(QLabel("Timer"))
        r.addStretch()
        self.minutes=QSpinBox(minimum=0,maximum=1440,value=10,suffix=" min")
        self.seconds=QSpinBox(minimum=0,maximum=59,suffix=" sec")
        r.addWidget(self.minutes)
        r.addWidget(self.seconds)
        self.rows={}
        for kind in ("timer","stopwatch"):
            if kind=="stopwatch":
                layout.addWidget(QLabel("Stopwatch"))
            r=row()
            clock=QLabel("00:00:00",objectName="clock")
            r.addWidget(clock,1)
            toggle=button(r,"Start",lambda checked=False,k=kind:self.control(k))
            reset=button(r,"Reset",lambda checked=False,k=kind:self.control(k,True))
            self.rows[kind]=(clock,toggle,reset)
        self.refresh()

    def show_near(self):
        self.refresh()
        self.adjustSize()
        self.position()
        self.show()
        self.raise_()
        self.activateWindow()
        self.editor.setFocus()

    def position(self):
        area=self.pet.screen().availableGeometry()
        x=self.pet.x()+self.pet.width()+12+(self.pet.badge.width()+4 if self.pet.badge.isVisible() else 0)
        if x+self.width()>area.right():
            x=self.pet.x()-self.width()-12
        self.move(max(area.left(),x),max(area.top()+36,min(self.pet.y(),area.bottom()-self.height()-8)))

    def save_note(self):
        note=self.editor.toPlainText()
        if not self.save_btn.isEnabled():
            return
        if not note.strip():
            self.info.setText("Write a note first.")
            return
        self.save_btn.setEnabled(False)
        def done(stamp):
            self.save_btn.setEnabled(True)
            if self.editor.toPlainText()==note:
                self.editor.clear()
            self.info.setText("Saved  ·  "+stamp)
        def error(_):
            self.save_btn.setEnabled(True)
            self.info.setText("Couldn't save. Close Word and retry. Your draft is still here.")
        self.pet.owner.run_job(lambda:notebook.append(note),done,error)

    def open_book(self):
        if not notebook.BOOK.exists():
            self.info.setText("Save your first note to create the notebook.")
            return
        try:
            os.startfile(str(notebook.BOOK))
        except OSError:
            self.info.setText("Open Elara Notes.docx in the Elara data folder.")
            os.startfile(str(notebook.BOOK.parent))

    def control(self,kind,reset=False):
        action="reset" if reset else self.rows[kind][1].text().lower()
        n=self.minutes.value()*60+self.seconds.value()
        if kind=="timer" and action=="start" and not n:
            self.info.setText("Choose a timer duration first.")
            return
        self.info.setText(self.buddy.handle((action,kind,n)))
        self.refresh()

    def refresh(self):
        plan=self.buddy.schedule
        task=next((t for t in plan.tasks if t["kind"]=="timer"),None)
        self.minutes.setEnabled(not task)
        self.seconds.setEnabled(not task)
        for kind,(clock,toggle,reset) in self.rows.items():
            if kind=="timer":
                active=bool(task)
                running=active and "left" not in task
                n=task.get("left",task["due"]-time.time()) if active else 0
            else:
                running=plan.started is not None
                n=plan.stopwatch()
                active=running or bool(n)
            clock.setText(duration(n if kind=="timer" else int(n)))
            toggle.setText("Pause" if running else "Resume" if active else "Start")
            reset.setEnabled(active)
