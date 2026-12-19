from PySide6.QtWidgets import QDialog, QVBoxLayout, QTextEdit, QPushButton

class History(QDialog):
    def __init__(self, parent, entries, saved=False):
        super().__init__(parent)
        self.setWindowTitle("Eva · History")
        self.resize(480,360)
        layout = QVBoxLayout(self)
        view = QTextEdit(readOnly=True)
        view.setPlainText("\n\n".join(reversed(entries)))
        layout.addWidget(view)
        clear = QPushButton("Clear history")
        def erase():
            from safety.confirmation import confirm
            from storage import history
            if confirm(self,"Clear Eva history?", "All stored entries" if saved else "This session",False):
                if saved:
                    history.clear()
                entries.clear()
                parent.entries.clear()
                view.clear()
        clear.clicked.connect(erase)
        layout.addWidget(clear)
