from PySide6.QtWidgets import QMessageBox,QCheckBox
from PySide6.QtCore import Qt

def confirm(parent,action,target,remember=True):
    key=(action,target)
    if remember and key in parent.allowed:
        return True
    box=QMessageBox(parent)
    box.setWindowTitle("Eva · Confirm")
    box.setTextFormat(Qt.PlainText)
    box.setText(action+"\n\n"+target)
    check=QCheckBox("Remember this exact approval for this session")
    if remember:
        box.setCheckBox(check)
    ok=box.addButton("Confirm",QMessageBox.AcceptRole)
    box.setDefaultButton(box.addButton(QMessageBox.Cancel))
    box.exec()
    if box.clickedButton()!=ok:
        return False
    if check.isChecked():
        parent.allowed.add(key)
    return True
