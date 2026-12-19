import unittest,tempfile
from pathlib import Path
from unittest.mock import patch
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication,QMessageBox
from PySide6.QtCore import QTimer
from ui.main_window import Elara
from ui.settings_window import Settings
from config.settings import DEFAULTS
from storage import history
from safety.confirmation import confirm

class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])

    def setUp(self):
        with patch("ui.controller.load",return_value=DEFAULTS.copy()):
            self.w=Elara()
        self.w.reveal()
        self.w.settings["Voice output"]=False
        self.addCleanup(self.w.close)

    def wait(self):
        import time
        for _ in range(500):
            self.app.processEvents()
            if not self.w.busy:
                return
            time.sleep(.01)
        self.fail("worker did not finish")

    def test_dialog(self):
        def cancel():
            self.app.activeModalWidget().button(QMessageBox.Cancel).click()
        QTimer.singleShot(20,cancel)
        self.assertFalse(confirm(self.w,"Test","Example"))
        self.assertEqual(self.w.allowed,set())

    @patch("ui.settings_window.devices",return_value=[])
    def test_settings(self,_):
        dlg=Settings(self.w,DEFAULTS)
        self.assertEqual({k:f() for k,f in dlg.getters.items()},DEFAULTS)

    def test_local_note_and_history(self):
        with tempfile.TemporaryDirectory() as folder, patch("safety.policy.FILES",Path(folder)), patch("storage.database.DATA",Path(folder)):
            self.w.field.setText("note First note")
            self.w.submit()
            self.wait()
            self.assertEqual(next(Path(folder).glob("*.txt")).read_text(),"First note")
            self.assertFalse((Path(folder)/"history.sqlite").exists())
            self.w.settings["Save history"]=True
            self.w.field.setText("help")
            self.w.submit()
            self.assertIn("show_help",history.recent()[0])
            history.clear()
            self.assertEqual(history.recent(),[])

    @patch("ui.controller.listen",return_value="Open Notepad")
    def test_voice_review(self,_):
        self.w.mic.click()
        self.wait()
        self.assertEqual(self.w.field.text(),"Open Notepad")
        self.assertFalse(self.w.field.isReadOnly())
        self.assertEqual(self.w.entries,[])

    @patch("ui.controller.listen",return_value="Hey Elara, what time is it?")
    @patch("ui.controller.speak")
    def test_auto_reply(self,speak,listen):
        self.w.settings["Voice output"]=True
        self.w.mic.click()
        self.wait()
        for _ in range(30):
            if speak.called:
                break
            QTest.qWait(20)
        speak.assert_called_once()
        self.assertEqual(self.w.intent,"answer_question")
        self.assertRegex(speak.call_args.args[0],r"^It's \d+:\d\d [AP]M\.")
        self.assertIn(speak.call_args.args[0],self.w.result.text())

    @patch("ui.controller.confirm",return_value=False)
    @patch("ui.controller.execute")
    def test_cancel(self,execute,_):
        self.w.field.setText("press enter")
        self.w.submit()
        self.assertIn("Cancelled",self.w.result.text())
        execute.assert_not_called()
