from pathlib import Path
from unittest.mock import patch
import tempfile,unittest,time,zipfile
from xml.etree import ElementTree as ET
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from ui.main_window import Elara
from storage import notebook
from companion.youtube import close_matching

class PocketTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])

    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        for mod in ["ui.companion.DATA","ui.pet.DATA","storage.notebook.BOOK"]:
            temp=patch(mod,self.root/"test.docx" if mod.endswith("BOOK") else self.root)
            temp.start()
            self.addCleanup(temp.stop)
        self.w=Elara()
        self.w.start_pet()
        self.addCleanup(self.w.close)
        self.pet=self.w.pet
        QTest.mouseDClick(self.pet,Qt.LeftButton)
        self.panel=self.pet.panel
        self.app.processEvents()

    def test_panel_clocks(self):
        self.assertTrue(self.panel.isVisible())
        self.assertFalse(self.w.isVisible())
        self.panel.rows["timer"][1].click()
        self.assertTrue(self.pet.badge.isVisible())
        self.assertGreater(self.pet.badge.x(),self.pet.x())
        self.assertIn("Timer",self.pet.badge.text())
        self.panel.rows["stopwatch"][1].click()
        self.assertIn("Watch",self.pet.badge.text())
        for kind in ("timer","stopwatch"):
            self.panel.rows[kind][1].click()
            self.panel.rows[kind][2].click()
        self.assertFalse(self.pet.badge.isVisible())

    def test_save(self):
        for text in ("First <part> & two","Next note\nLine 2"):
            self.panel.editor.setPlainText(text)
            self.panel.save_btn.click()
            for _ in range(500):
                self.app.processEvents()
                if self.panel.save_btn.isEnabled():
                    break
                time.sleep(.01)
            self.assertEqual(self.panel.editor.toPlainText(),"")
        with zipfile.ZipFile(notebook.BOOK) as doc:
            self.assertIsNone(doc.testzip())
            root=ET.fromstring(doc.read(notebook.DOC))
            body=" ".join(root.itertext())
            self.assertIn("First <part> & two",body)
            self.assertIn("Next note",body)
            self.assertIn("Line 2",body)
            self.assertRegex(body,r"\d\d:\d\d:\d\d")
            self.assertEqual(len(root.findall(".//{*}p")),5)

    def test_corrupt_book_preserved(self):
        notebook.BOOK.write_bytes(b"original")
        with self.assertRaises(zipfile.BadZipFile):
            notebook.append("new")
        self.assertEqual(notebook.BOOK.read_bytes(),b"original")

    @patch("ui.companion.QApplication.beep")
    def test_reminder(self,beep):
        self.pet.pin_here(True)
        self.w.companion.water.timeout.emit()
        self.assertIsNone(self.pet.motion)
        self.assertFalse(self.pet.step.isActive())
        cloud=self.w.companion.toast
        self.assertTrue(cloud.isVisible())
        self.assertEqual(cloud.grab().toImage().pixelColor(0,0).alpha(),0)
        self.pet.move(50,0)
        self.app.processEvents()
        self.assertTrue(cloud.below)
        self.assertGreaterEqual(cloud.y(),self.pet.height())
        self.assertIn("water",self.w.companion.toast.body.text())
        self.pet.grab()
        self.pet.stop_motion()
        self.assertFalse(self.pet.step.isActive())

    @patch("companion.youtube.video_target",return_value=None)
    @patch("pyautogui.hotkey")
    def test_changed_tab(self,key,target):
        self.assertFalse(close_matching((1,("chrome","test"))))
        key.assert_not_called()
