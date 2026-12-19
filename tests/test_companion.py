import asyncio
import tempfile
import unittest
from unittest.mock import patch,Mock,AsyncMock
from pathlib import Path
from companion.planner import parse,Planner
from companion.youtube import Watch,matches,inspect_session
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from config.settings import DEFAULTS
from ui.main_window import Elara

class Schedule(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.file=Path(tmp.name)/"schedule.json"
        self.plan=Planner(self.file)

    def test_phrases(self):
        self.assertEqual(parse("Set a timer."),("start","stopwatch",0))
        self.assertEqual(parse("start a stop watch"),("start","stopwatch",0))
        self.assertEqual(parse("Timer for five minutes"),("start","timer",300))
        self.assertEqual(parse("start focus for half an hour"),("start","focus",1800))
        self.assertEqual(parse("remind me to call Jo in 1 hour"),("remind","call Jo",3600))
        self.assertEqual(parse("Remind me in 10 minutes to stretch."),("remind","stretch",600))
        self.assertEqual(parse("Take a note: Lunch at 2"),("note","Lunch at 2",0))
        self.assertIsNone(parse("type start timer"))

    @patch("companion.planner.time.monotonic")
    def test_stopwatch(self,clock):
        clock.return_value=1
        self.plan.apply(*parse("set a timer"))
        clock.return_value=4
        self.plan.apply(*parse("pause stopwatch"))
        clock.return_value=10
        self.assertEqual(self.plan.stopwatch(),3)
        self.plan.apply(*parse("resume stopwatch"))
        clock.return_value=12
        self.assertEqual(self.plan.stopwatch(),5)
        self.plan.apply(*parse("reset stopwatch"))
        self.assertEqual(self.plan.stopwatch(),0)

    @patch("companion.planner.time.time")
    def test_resume_restore(self,clock):
        clock.return_value=50
        self.plan.apply(*parse("timer for 30 seconds"))
        clock.return_value=60
        self.plan.apply(*parse("pause timer"))
        new=Planner(self.file)
        self.assertEqual(new.due(1000),[])
        clock.return_value=1000
        new.apply(*parse("resume timer"))
        self.assertFalse(new.due(1019))
        self.assertEqual(new.due(1020)[0]["kind"],"timer")
        self.assertFalse(Planner(self.file).tasks)

    def test_focus(self):
        self.plan.apply(*parse("start focus"))
        self.assertTrue(self.plan.focusing())
        self.plan.apply(*parse("pause focus"))
        self.assertFalse(self.plan.focusing())
        self.plan.apply(*parse("resume focus"))
        self.assertTrue(self.plan.focusing())
        self.plan.apply(*parse("end focus"))
        self.assertFalse(self.plan.tasks)

    def test_reminders(self):
        for cmd in ("remind me to eat in 5 minutes","remind me to rest in 2 minutes"):
            self.plan.apply(*parse(cmd))
        self.plan.apply(*parse("cancel reminder"))
        self.assertEqual(self.plan.tasks[0]["text"],"eat")
        self.assertEqual(len(self.plan.tasks),1)

class Media(unittest.TestCase):
    def test_accounting(self):
        w=Watch()
        for n in range(0,1800,15):
            w.count("playing",n)
        self.assertFalse(w.reached(30,False,1785))
        w.count("playing",1800)
        self.assertTrue(w.reached(30,False,1800))
        w.count("paused",1801)
        self.assertEqual(w.total,0)
        self.assertTrue(w.reached(30,True,1802))

    def test_matches(self):
        self.assertTrue(matches(("chrome","cat"),"Chrome","Cat"))
        self.assertFalse(matches(("chrome","cat"),"Spotify","Cat"))
        self.assertFalse(matches(("chrome","cat"),"Chrome","Dogs"))

    @patch("companion.youtube.foreground",return_value=("chrome","cat"))
    def test_targeted_pause(self,fg):
        from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionPlaybackStatus as Status
        session=Mock(source_app_user_model_id="Chrome")
        session.try_get_media_properties_async=AsyncMock(return_value=Mock(title="Cat"))
        session.try_pause_async=AsyncMock(return_value=True)
        session.get_playback_info.return_value.playback_status=Status.PLAYING
        manager=Mock()
        manager.get_sessions.return_value=[session]
        with patch("winrt.windows.media.control.GlobalSystemMediaTransportControlsSessionManager") as cls:
            cls.request_async=AsyncMock(return_value=manager)
            def run():
                return asyncio.run(inspect_session(("chrome","cat"),lambda:True))
            self.assertEqual(run(),"paused")
            session.try_pause_async.assert_awaited_once()
            fg.return_value=None
            self.assertEqual(run(),"idle")
            manager.get_sessions.return_value=[session,session]
            self.assertEqual(run(),"unknown")
            session.try_pause_async.assert_awaited_once()

class Popup(unittest.TestCase):
    @patch("ui.companion.QApplication.beep")
    def test_popup(self,beep):
        app=QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder, patch("ui.companion.DATA",Path(folder)),patch("ui.controller.load",return_value=DEFAULTS.copy()):
            w=Elara()
            try:
                w.settings["Voice output"]=False
                w.reveal()
                c=w.companion
                self.assertEqual(c.water.interval(),1800000)
                self.assertFalse(c.clock.isActive())
                w.field.setText("timer for 1 second")
                w.submit()
                w.hide()
                QTest.qWait(1350)
                app.processEvents()
                self.assertTrue(c.toast.isVisible())
                c.toast.snooze()
                self.assertFalse(c.toast.isVisible())
                self.assertEqual(c.schedule.tasks[0]["kind"],"reminder")
                c.water.timeout.emit()
                self.assertIn("water",c.toast.body.text())
                c.dismiss()
                self.assertFalse(c.pending)
            finally:
                w.close()
