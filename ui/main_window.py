from PySide6.QtCore import Qt, Signal
from ui.controller import Controller
from ui.hotkey import Shortcut
from ui.companion import Companion
from PySide6.QtGui import QIcon, QShortcut
from PySide6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QLineEdit, QPushButton, QSystemTrayIcon, QMenu, QLabel)
from ui.styles import STYLE

class Elara(QWidget,Controller,Shortcut):
    ready=Signal(object)
    nativeEvent=Shortcut.nativeEvent

    def __init__(self):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowTitle("Eva")
        QApplication.instance().setStyleSheet(STYLE)
        self.entries = []
        self.setFixedWidth(500)
        self.move(QApplication.primaryScreen().availableGeometry().topLeft() + self.offset())
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0,0,0,0)
        bar = QWidget(objectName="bar")
        outer.addWidget(bar)
        stack = QVBoxLayout(bar)
        stack.setContentsMargins(12,12,12,12)
        row = QHBoxLayout()
        stack.addLayout(row)
        def button(label, tip, fn, name="", size=36):
            b = QPushButton(label, objectName=name, toolTip=tip)
            b.setFixedSize(size,size)
            b.clicked.connect(fn)
            row.addWidget(b)
            return b
        logo = button("E","Eva menu",self.popup,"logo")
        self.field = QLineEdit(placeholderText="Ask Eva… “What time is it?”")
        row.addWidget(self.field,1)
        self.field.returnPressed.connect(self.submit)
        QShortcut("Escape",self,activated=self.clear)
        QShortcut("Ctrl+Return",self,activated=self.submit)
        QShortcut("Ctrl+Enter",self,activated=self.submit)
        self.quiet=button("■","Stop speaking",lambda:self.silence.set(),size=28)
        self.quiet.hide()
        self.mic=button("🎙","Start or stop listening",self.microphone,"mic")
        self.mic.setStyleSheet("font: 16pt 'Segoe UI Emoji'")
        self.field.setMaxLength(4000)
        self.field.setToolTip("Idle · Enter to submit")
        button("−","Hide",self.hide,size=28)
        self.close_box=button("×","Close command box",self.hide,size=28)
        self.result = QLabel(wordWrap=True)
        self.result.setMinimumWidth(1)
        self.result.setTextFormat(Qt.PlainText)
        self.result.setTextInteractionFlags(Qt.TextSelectableByMouse)
        stack.addWidget(self.result)
        self.result.hide()
        self.menu = QMenu(self)
        self.menu.addAction("Show Eva",self.reveal)
        self.menu.addAction("Hide Eva",self.hide)
        self.menu.addAction("View command history",self.history)
        self.setup()
        self.companion=Companion(self,stack,logo)
        self.menu.addAction("Exit Eva",self.close)
        self.setWindowIcon(self.companion.icons[0])
        self.tray = QSystemTrayIcon(self.windowIcon(),self)
        self.tray.setToolTip("Eva")
        self.tray.setContextMenu(self.menu)
        self.tray.activated.connect(lambda r: self.reveal() if r == QSystemTrayIcon.Trigger else None)
        self.tray.show()
        self.adjustSize()

    def start_pet(self):
        from ui.pet import Pet
        self.pet=Pet(self)
        self.tray.setContextMenu(self.pet.menu)
        self.tray.activated.disconnect()
        self.tray.activated.connect(self.pet_menu)
        self.pet.show()
        self.companion.refresh()
        if self.companion.pending:
            self.pet.visit(self.companion.toast)
        self.pet_tip()

    def pet_menu(self,reason):
        if reason==QSystemTrayIcon.Trigger:
            from PySide6.QtGui import QCursor
            self.pet.menu.popup(QCursor.pos())

    def pet_tip(self):
        tip="Eva · "+self.settings["Shortcut"]+" for commands"
        self.tray.setToolTip(tip)
        self.pet.setToolTip(tip)
        if not self.hotkey_ok:
            self.tray.showMessage("Eva","Shortcut busy. Right-click the kitten and choose another in Settings.")

    def toggle_box(self):
        if hasattr(self,"pet") and self.pet.motion=="burrow":
            self.pet.recall()
            return
        if QApplication.activeModalWidget():
            return
        if self.isVisible():
            self.hide()
        else:
            self.reveal()

    def offset(self):
        from PySide6.QtCore import QPoint
        return QPoint(20,20)

    def mousePressEvent(self,event):
        if event.button() == Qt.LeftButton:
            self.windowHandle().startSystemMove()

    def popup(self):
        self.menu.popup(self.mapToGlobal(self.rect().bottomLeft()))

    def reveal(self):
        self.showNormal()
        self.companion.refresh()
        self.raise_()
        self.activateWindow()
        self.field.setFocus()

    def clear(self):
        self.field.clear()
        self.result.hide()
        self.adjustSize()

    def closeEvent(self,event):
        if event.spontaneous() and self.isVisible() and hasattr(self,"pet"):
            event.ignore()
            self.hide()
            return
        if hasattr(self,"pet"):
            self.pet.close()
            QApplication.quit()
        self.companion.close()
        self.stop.set()
        self.silence.set()
        self.unregister()
        self.tray.hide()
        super().closeEvent(event)
