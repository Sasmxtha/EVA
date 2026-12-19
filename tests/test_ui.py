import unittest
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt
from ui.main_window import Elara

class WindowTest(unittest.TestCase):
    def test_bar(self):
        app = QApplication.instance() or QApplication([])
        w = Elara()
        w.settings["Voice output"]=False
        w.reveal()
        app.processEvents()
        QTest.keyClicks(w.field,"help")
        QTest.keyClick(w.field,Qt.Key_Return)
        self.assertEqual(w.field.text(),"")
        self.assertTrue(w.entries)
        QTest.keyClicks(w.field,"draft")
        QTest.keyClick(w.field,Qt.Key_Escape)
        self.assertFalse(w.field.text())
        QTest.keyClicks(w.field,"help")
        QTest.keyClick(w.field,Qt.Key_Return,Qt.ControlModifier)
        self.assertEqual(len(w.entries),2)
        self.assertEqual(w.tray.toolTip(),"Eva")
        w.menu.actions()[1].trigger()
        self.assertTrue(w.isHidden())
        w.menu.actions()[0].trigger()
        self.assertTrue(w.isVisible())
        w.close()
