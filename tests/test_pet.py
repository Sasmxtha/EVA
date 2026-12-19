import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QPoint,Qt
from PySide6.QtTest import QTest
from ui.main_window import Elara
from ui.pet import rotation

class PetTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])

    def setUp(self):
        self.folder=tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        for module in ("ui.pet.DATA","ui.companion.DATA"):
            temp=patch(module,Path(self.folder.name))
            temp.start()
            self.addCleanup(temp.stop)
        self.w=Elara()
        self.w.start_pet()
        self.addCleanup(self.w.close)
        self.p=self.w.pet
        self.app.processEvents()

    def test_toggle(self):
        self.assertTrue(self.p.isVisible())
        self.assertFalse(self.w.isVisible())
        self.w.toggle_box()
        self.assertTrue(self.w.isVisible())
        self.w.toggle_box()
        self.assertFalse(self.w.isVisible())
        self.assertTrue(self.p.isVisible())

    def test_art_frames(self):
        pet=self.p
        self.assertEqual(pet.art.running.width(),648)
        self.assertEqual(pet.art.poses.width(),627)
        size=pet.size()
        pos=pet.pos()
        for key,times in (("work",(0,.8,14)),("nap",(0,3,8)),("juice",(0,6,10))):
            pet.play_scene(key)
            images=[]
            for t in times:
                pet.phase=t
                images.append(pet.grab().toImage())
            self.assertNotEqual(images[0],images[1])
            self.assertNotEqual(images[1],images[2])
            pet.stop_motion()
            self.assertEqual(pet.size(),size)
            self.assertEqual(pet.pos(),pos)

    def test_activity_rotation(self):
        self.p.pin_here(True)
        kinds=set()
        for _ in range(20):
            self.p.random_scene()
            kinds.add(self.p.motion or "sit")
            self.assertFalse(self.p.grab().isNull())
        self.assertEqual(kinds,{"nap","work","juice","sit"})
        self.assertFalse(self.p.rest.isActive())

    def test_percentages(self):
        for _ in range(100):
            slots=rotation()
            self.assertEqual(len(slots),20)
            self.assertTrue(all(n==65000 for k,n in slots))
            self.assertTrue(all(k=="sit" for k,n in slots[::2]))
            for key,pct in dict(work=20,nap=10,juice=15,burrow=5,sit=50).items():
                self.assertEqual(sum(k==key for k,n in slots)*5,pct)

    def test_clock_range(self):
        with patch("ui.pet.random.randint",side_effect=[2,4]) as rng:
            for interval in (130700,260700):
                self.p.schedule()
                rng.assert_called_with(2,4)
                self.assertEqual(self.p.rest.interval(),interval)

    def test_paw_lick(self):
        from unittest.mock import Mock
        self.p.random_scene()
        self.assertTrue(self.p.groom.isActive())
        self.p.groom_paws()
        self.assertEqual(self.p.motion,"groom")
        initial=self.p.grab().toImage()
        self.p.phase=1.8
        self.assertNotEqual(initial,self.p.grab().toImage())
        self.p.elapsed=Mock()
        self.p.elapsed.elapsed.return_value=6500
        self.p.advance()
        self.assertIsNone(self.p.motion)
        self.assertFalse(self.p.step.isActive())
        self.assertTrue(self.p.activity.isActive())

    def test_thought(self):
        self.assertEqual(self.p.breaks.interval(),45*60000)
        self.p.move(0,0)
        self.p.breaks.timeout.emit()
        b=self.p.thought
        self.assertTrue(b.isVisible())
        self.assertTrue(b.below)
        self.assertEqual(self.p.motion,"nap")
        for _ in range(12):
            b.advance()
        self.assertFalse(b.grab().isNull())
        self.assertEqual(b.timer.interval(),12000)
        b.advance()
        self.assertFalse(b.isVisible())
        self.w.settings.update({"Rest reminders":False,"Random kitty activities":False})
        self.p.configure_scenes()
        self.assertFalse(self.p.breaks.isActive())
        self.assertFalse(self.p.activity.isActive())

    def test_close_box_keeps_kitten(self):
        self.w.toggle_box()
        QTest.mouseClick(self.w.close_box,Qt.LeftButton)
        self.assertTrue(self.w.isHidden())
        self.assertTrue(self.p.isVisible())
        self.assertTrue(self.w.tray.isVisible())
        self.assertTrue(self.p.rest.isActive())
        self.w.toggle_box()
        self.assertTrue(self.w.isVisible())

    def test_drop(self):
        pos=self.p.pos()
        QTest.mousePress(self.p,Qt.LeftButton,pos=QPoint(30,30))
        QTest.mouseMove(self.p,QPoint(10,10))
        QTest.mouseRelease(self.p,Qt.LeftButton,pos=QPoint(30,30))
        self.assertNotEqual(pos,self.p.pos())
        self.assertFalse(self.w.isVisible())
        self.assertEqual(self.p.anchor,self.p.pos())
        self.p.pin_here(True)
        self.p.wander()
        self.assertFalse(self.p.step.isActive())
        self.assertFalse(self.p.rest.isActive())
        self.assertTrue(self.p.path.exists())

    def test_walk(self):
        self.assertTrue(120000<=self.p.rest.interval()<=300000)
        self.p.wander()
        self.assertTrue(120000<=self.p.rest.interval()<=300000)
        self.assertTrue(self.p.rest.isActive())
        self.assertTrue(self.p.step.isActive())
        QTest.qWait(160)
        self.assertTrue(self.p.screen().availableGeometry().contains(self.p.geometry()))
        self.p.choose_size(64)
        self.assertEqual(self.p.height(),64)
        self.assertFalse(self.p.step.isActive())
        self.p.expression()
        self.assertNotEqual(self.p.pose,"idle")
        self.p.expression()
        self.assertEqual(self.p.pose,"idle")

    def hide_kitty(self):
        from unittest.mock import Mock
        self.p.elapsed=Mock()
        self.p.elapsed.elapsed.return_value=0
        self.p.choices=[("burrow",65000)]
        self.p.random_scene()
        self.assertEqual(self.p.motion,"burrow")
        self.p.elapsed.elapsed.return_value=1250
        self.p.advance()
        self.assertTrue(self.p.burrow.isVisible())
        self.assertFalse(self.p.grab().isNull())
        self.p.elapsed.elapsed.return_value=2600
        self.p.advance()
        self.assertTrue(self.p.isHidden())
        self.assertFalse(self.p.step.isActive())
        self.assertTrue(self.p.burrow.wait.interval()==60000)

    def test_auto_return(self):
        interval=self.p.rest.interval()
        self.hide_kitty()
        self.assertEqual(self.p.burrow.wait.interval(),60000)
        self.p.elapsed.elapsed.return_value=500
        self.p.burrow.emerge()
        self.assertTrue(self.p.burrow.isVisible())
        self.p.elapsed.elapsed.return_value=2600
        self.p.advance()
        self.assertTrue(self.p.isVisible())
        self.assertIsNone(self.p.motion)
        self.assertTrue(self.p.rest.isActive())
        self.assertEqual(self.p.rest.interval(),interval)
        self.assertFalse(self.p.burrow.wait.isActive())

    def test_full_cycle(self):
        from unittest.mock import Mock
        self.p.elapsed=Mock()
        self.p.choices=rotation()
        actual={}
        for _ in range(20):
            self.p.elapsed.elapsed.return_value=0
            self.p.random_scene()
            length=self.p.burrow.slot_ms if self.p.motion=="burrow" else self.p.activity.interval()
            actual[self.p.motion or "sit"]=actual.get(self.p.motion or "sit",0)+length
            if self.p.motion=="burrow":
                self.p.elapsed.elapsed.return_value=2500
                self.p.advance()
                self.p.burrow.emerge()
            elif self.p.motion:
                self.p.elapsed.elapsed.return_value=actual[self.p.motion]-1
                self.p.advance()
                self.assertIsNotNone(self.p.motion)
        self.assertEqual(actual,dict(work=260000,nap=130000,juice=195000,burrow=65000,sit=650000))

    def test_recall(self):
        self.hide_kitty()
        self.w.toggle_box()
        self.assertTrue(self.p.isVisible())
        self.assertTrue(self.w.isHidden())
        self.assertFalse(self.p.burrow.wait.isActive())
        self.w.toggle_box()
        self.assertTrue(self.w.isVisible())

    @patch("ui.companion.QApplication.beep")
    def test_water_interrupt(self,beep):
        self.hide_kitty()
        self.w.companion.water.timeout.emit()
        self.assertTrue(self.p.isVisible())
        self.assertFalse(self.p.burrow.wait.isActive())
        self.assertIsNone(self.p.motion)
        self.assertTrue(self.w.companion.toast.isVisible())

    def test_stride_and_landing(self):
        from unittest.mock import Mock
        pet=self.p
        pet.elapsed=Mock()
        original_width=pet.width()
        for start,end in ((100,400),(400,100)):
            pet.move(start,130)
            pet.origin=pet.pos()
            pet.dest=QPoint(end,130)
            pet.run_to()
            poses=[]
            for fraction in (.1,.25,.4,.65,.8,1):
                pet.elapsed.elapsed.return_value=round(pet.travel_ms*fraction)
                pet.advance()
                poses.append(pet.grab().toImage())
            self.assertNotEqual(poses[1],poses[2])
            self.assertEqual(pet.pos(),QPoint(end,130))
            self.assertEqual(pet.width(),original_width)
            self.assertFalse(pet.step.isActive())
            self.assertTrue(pet.rest.isActive())
