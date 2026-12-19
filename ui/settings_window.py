from PySide6.QtWidgets import (QDialog,QFormLayout,QCheckBox,QSpinBox,QLineEdit,
    QComboBox,QDialogButtonBox,QLabel,QVBoxLayout,QScrollArea,QWidget)
from voice.speech_to_text import devices

class Settings(QDialog):
    def __init__(self,parent,s):
        super().__init__(parent)
        self.setWindowTitle("Eva · Settings")
        self.resize(560,600)
        layout=QVBoxLayout(self)
        scroll=QScrollArea(widgetResizable=True)
        page=QWidget()
        scroll.setWidget(page)
        layout.addWidget(scroll)
        form=QFormLayout(page)
        form.addRow(QLabel("Set ELARA_AI_API_KEY and ELARA_AI_BASE_URL in .env, then restart."))
        choices={"Provider":["Offline","OpenAI compatible"],"Whisper":["tiny","base","small","medium","large-v3"],
            "Microphone":["Default"]+devices(),"Theme":["Midnight","Graphite"],
            "Shortcut":["Ctrl+Space","Ctrl+Alt+E","Alt+Space","Ctrl+Shift+Space"]}
        limits={"Words per minute":(80,320),"Volume":(0,100),"Width":(410,900),"Silence seconds":(1,10)}
        limits.update({"Water interval (minutes)":(1,240),"Focus minutes":(1,240),"YouTube minutes":(1,240)})
        limits["Rest interval (minutes)"]=(1,240)
        self.getters={}
        for key,value in s.items():
            if key in choices:
                w=QComboBox()
                w.addItems(choices[key])
                w.setCurrentText(value)
                getter=w.currentText
            elif isinstance(value,bool):
                w=QCheckBox(key)
                w.setChecked(value)
                getter=w.isChecked
            elif key in limits:
                w=QSpinBox()
                w.setRange(*limits[key])
                w.setValue(value)
                getter=w.value
            else:
                w=QLineEdit(value)
                getter=w.text
            self.getters[key]=getter
            if isinstance(value,bool):
                form.addRow(w)
            else:
                form.addRow(key,w)
        form.addRow(QLabel("Saved history includes full commands and results in plain text."))
        buttons=QDialogButtonBox(QDialogButtonBox.Save|QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
