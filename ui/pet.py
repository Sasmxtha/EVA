"""An independent, non-activating desktop sprite with occasional short hops."""
import json
import math
import random
from PySide6.QtCore import Qt,QPoint,QTimer,QRectF,QElapsedTimer
from PySide6.QtGui import (QPixmap,QPainter,QPainterPath,QColor,QPen,
                           QLinearGradient,QCursor)
from PySide6.QtWidgets import QApplication,QMenu,QWidget,QLabel
from ui.motion import draw
from ui.gait import bound as draw_run
from ui.hideaway import Burrow
from ui.illustrations import ART,Illustrations
from ui.scenes import Thought,SCENES,scene
from ui.pocket import Pocket
from companion.planner import duration
import time
from utils.paths import DATA

SHARES={"sit":50,"work":20,"nap":10,"juice":15,"burrow":5}
BLOCK=65000

def rotation():
    """Equal-length blocks. A quiet minute always separates active scenes."""
    actions=[key for key,pct in SHARES.items() if key!="sit" for _ in range(pct//5)]
    random.shuffle(actions)
    return [(key,BLOCK) for action in actions for key in ("sit",action)]

def sprite():
    # PyInstaller preserves the same art directory as a source checkout.
    return QPixmap(str(ART/"headset-kitten.png"))

class Pet(QWidget):
    def __init__(self,owner):
        super().__init__(None,Qt.Tool|Qt.FramelessWindowHint|Qt.WindowStaysOnTopHint|Qt.WindowDoesNotAcceptFocus)
        self.owner=owner
        self.setWindowTitle("Eva")
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.path=DATA/"pet.json"
        self.pix=sprite()
        self.art=Illustrations()
        self.drag=None
        self.pose="idle"
        self.motion=None
        self.phase=0
        self.panel=None
        self.before_clock=None
        self.badge=QLabel(None,Qt.Tool|Qt.FramelessWindowHint|Qt.WindowStaysOnTopHint|Qt.WindowDoesNotAcceptFocus)
        self.badge.setAttribute(Qt.WA_ShowWithoutActivating)
        self.badge.setStyleSheet("background:#211f32; color:#9cf4d9; padding:6px 9px; font:bold 11pt Consolas")
        self.step=QTimer(self)
        self.step.setInterval(75)
        self.step.timeout.connect(self.advance)
        self.elapsed=QElapsedTimer()
        self.rest=QTimer(self)
        self.rest.setSingleShot(True)
        self.rest.setTimerType(Qt.PreciseTimer)
        self.rest.timeout.connect(self.wander)
        self.mood=QTimer(self)
        self.mood.setSingleShot(True)
        self.mood.timeout.connect(self.expression)
        self.thought=Thought(self)
        self.burrow=Burrow(self)
        self.automatic=False
        self.breaks=QTimer(self)
        self.breaks.timeout.connect(self.rest_thought)
        self.activity=QTimer(self)
        self.activity.setSingleShot(True)
        self.activity.setTimerType(Qt.PreciseTimer)
        self.activity.timeout.connect(self.random_scene)
        self.choices=[]
        self.groom=QTimer(self)
        self.groom.setSingleShot(True)
        self.groom.timeout.connect(self.groom_paws)
        area=QApplication.primaryScreen().availableGeometry()
        self.height_px=88
        self.pinned=False
        self.anchor=area.bottomRight()-QPoint(130,125)
        try:
            saved=json.loads(self.path.read_text())
            x,y=saved["x"],saved["y"]
            if type(x)==type(y)==int and max(abs(x),abs(y))<100000:
                self.anchor=QPoint(x,y)
            if saved.get("size") in (64,88,116):
                self.height_px=saved["size"]
            self.pinned=bool(saved.get("pinned"))
        except (OSError,KeyError,TypeError,ValueError):
            pass
        self.resize_pet(self.height_px)
        self.move(self.anchor)
        self.menu=QMenu(self)
        self.menu.addAction("Bring kitty back",self.recall)
        self.menu.addAction("Notes and time",self.open_panel)
        activities=self.menu.addMenu("Kitty activities")
        activities.addAction("Jump into a hole",self.burrow.begin)
        activities.addAction("Lick paws",self.groom_paws)
        for key,label in (("work","Work on laptop"),("nap","Nap on beanbag"),("juice","Sip juice")):
            activities.addAction(label,lambda checked=False,k=key:self.play_scene(k))
        activities.addAction("Show rest reminder",self.rest_thought)
        self.pin=self.menu.addAction("Stay here",self.pin_here)
        self.pin.setCheckable(True)
        self.pin.setChecked(self.pinned)
        sizes=self.menu.addMenu("Kitten size")
        for label,h in (("Tiny",64),("Small",88),("Medium",116)):
            sizes.addAction(label,lambda checked=False,n=h:self.choose_size(n))
        self.menu.addAction("Settings",owner.configure)
        self.menu.addAction("Exit Eva",owner.close)
        self.schedule()
        self.configure_scenes()
        self.mood.start(7000)
        QApplication.instance().screenRemoved.connect(self.rehome)

    def configure_scenes(self):
        settings=self.owner.settings
        interval=settings["Rest interval (minutes)"]*60000
        if settings["Rest reminders"]:
            if not self.breaks.isActive() or self.breaks.interval()!=interval:
                self.breaks.start(interval)
        else:
            self.breaks.stop()
        if settings["Random kitty activities"]:
            if not self.activity.isActive():
                self.activity.start(1000)
        else:
            self.activity.stop()
            self.groom.stop()
            self.choices.clear()
            if self.automatic:
                self.stop_motion()

    def random_scene(self):
        if not self.owner.settings["Random kitty activities"]:
            return
        if self.automatic and self.motion in SCENES:
            self.stop_motion()
        if (self.motion or self.drag is not None or self.menu.isVisible() or
                (self.panel and self.panel.isVisible()) or self.thought.isVisible()):
            self.activity.start(100 if self.motion=="burrow" else 1500)
            return
        allow_hole=not (self.pinned or self.badge.isVisible() or self.owner.companion.schedule.focusing())
        if not self.choices:
            self.choices=rotation()
        key,length=self.choices.pop(0)
        if key=="burrow" and not allow_hole:
            key="sit"
        self.groom.stop()
        self.last_scene=key
        if key=="burrow":
            self.burrow.begin(length)
        elif key=="sit":
            self.groom.start(random.randint(17000,45000))
        else:
            self.play_scene(key)
        self.automatic=True
        if key!="burrow":
            self.activity.start(length)

    def groom_paws(self):
        if self.motion or self.drag is not None or self.art.groom.isNull():
            return
        self.motion="groom"
        self.phase=0
        self.elapsed.start()
        self.step.start(160)
        self.update()

    def play_scene(self,key):
        if self.motion=="burrow":
            self.recall()
        if self.motion in ("run","lift") or self.drag is not None:
            return
        self.stop_motion()
        self.last_scene=self.motion=key
        self.scene_home=self.pos()
        width=self.height()
        center=self.geometry().center()
        self.setFixedWidth(width)
        self.move(self.bound(QPoint(center.x()-(width-1)//2,self.y())))
        if self.badge.isVisible():
            self.place_badge()
        self.phase=0
        self.elapsed.start()
        self.step.start({"work":350,"nap":500,"juice":400}[key])
        self.update()

    def rest_thought(self):
        self.play_scene("nap")
        self.thought.pop()

    def recall(self):
        self.stop_motion()
        self.move(self.bound(self.anchor))
        self.show()
        self.raise_()
        self.schedule()

    def rehome(self,*args):
        self.stop_motion()
        self.anchor=self.bound(self.anchor)
        self.move(self.anchor)
        self.schedule()

    def bound(self,pos,screen=None):
        screen=screen or QApplication.screenAt(pos+QPoint(self.width()//2,self.height()//2)) or QApplication.primaryScreen()
        rect=screen.availableGeometry()
        extra=self.badge.width()+6 if self.badge.isVisible() else 0
        return QPoint(max(rect.left(),min(pos.x(),rect.right()-self.width()+1-extra)),
                      max(rect.top(),min(pos.y(),rect.bottom()-self.height()+1)))

    def resize_pet(self,n):
        self.height_px=n
        self.setFixedSize(round(n*.76),n)
        self.anchor=self.bound(self.anchor)

    def choose_size(self,n):
        self.stop_motion()
        self.anchor=self.pos()
        self.resize_pet(n)
        self.move(self.anchor)
        self.save()
        self.schedule()

    def save(self):
        try:
            self.path.write_text(json.dumps(dict(x=self.anchor.x(),y=self.anchor.y(),
                size=self.height_px,pinned=self.pinned)))
        except OSError:
            self.owner.tray.showMessage("Eva","Couldn't save kitten position.")

    def pin_here(self,checked):
        self.pinned=checked
        self.stop_motion()
        self.anchor=self.pos()
        self.save()
        self.schedule()

    def schedule(self):
        self.rest.stop()
        offset=self.travel_ms if self.motion=="run" else 1000
        if not self.pinned:
            self.rest.start(random.randint(2,4)*BLOCK+offset-300)
        if self.owner.settings["Random kitty activities"]:
            self.activity.start(offset)

    def open_panel(self):
        if self.motion=="burrow":
            self.recall()
        if self.panel is None:
            self.panel=Pocket(self)
        self.panel.show_near()

    def mouseDoubleClickEvent(self,event):
        if event.button()==Qt.LeftButton:
            self.drag=None
            self.pose="idle"
            self.mood.start(15000)
            self.schedule()
            self.update()
            self.open_panel()

    def update_clocks(self):
        plan=self.owner.companion.schedule
        lines=[]
        for task in plan.tasks:
            if task["kind"] in ("timer","focus"):
                name="Focus" if task["kind"]=="focus" else "Timer"
                lines.append(name+(" Ⅱ " if "left" in task else " ")+duration(task.get("left",task["due"]-time.time())))
        if plan.started is not None or plan.elapsed:
            lines.append(("Watch " if plan.started is not None else "Ⅱ ")+duration(int(plan.stopwatch())))
        if lines:
            previous=self.badge.size()
            first=not self.badge.isVisible()
            self.badge.setText("\n".join(lines))
            self.badge.adjustSize()
            self.badge.show()
            if first or self.badge.size()!=previous:
                target=self.bound(self.pos())
                if first and target!=self.pos():
                    self.before_clock=self.pos()
                self.move(target)
                if self.panel and self.panel.isVisible():
                    self.panel.position()
            self.place_badge()
        else:
            self.badge.hide()
            if self.before_clock is not None:
                if not self.motion:
                    self.move(self.bound(self.before_clock))
                self.before_clock=None
        if self.panel and self.panel.isVisible():
            self.panel.refresh()
        return bool(lines)

    def place_badge(self):
        rect=self.screen().availableGeometry()
        x=self.x()+self.width()+3
        y=self.y()+(self.height()-self.badge.height())//2
        if x+self.badge.width()>rect.right():
            x=rect.right()-self.badge.width()
            y=self.y()-self.badge.height()-3 if self.y()>rect.top()+self.badge.height()+3 else self.y()+self.height()
        self.badge.move(x,max(rect.top(),min(y,rect.bottom()-self.badge.height())))

    def moveEvent(self,event):
        if hasattr(self,"thought") and self.thought.isVisible():
            self.thought.place()
        if hasattr(self,"badge") and self.badge.isVisible():
            self.place_badge()
        super().moveEvent(event)

    def stop_motion(self):
        self.groom.stop()
        self.automatic=False
        self.step.stop()
        if self.motion in SCENES:
            self.setFixedWidth(round(self.height()*.76))
            self.move(self.bound(self.scene_home))
            if self.badge.isVisible():
                self.place_badge()
        if self.motion=="burrow":
            self.burrow.cancel()
            self.schedule()
        if self.motion=="run":
            center=self.geometry().center()
            self.setFixedWidth(round(self.height()*.76))
            self.move(self.bound(center-QPoint((self.width()-1)//2,(self.height()-1)//2)))
            if self.badge.isVisible():
                self.place_badge()
        self.motion=None
        self.update()

    def exercise(self):
        self.stop_motion()
        self.step.setInterval(110)
        self.motion="lift"
        self.phase=0
        self.elapsed.start()
        self.step.start()
        self.update()

    def visit(self,toast):
        if self.drag is not None:
            return
        self.rest.stop()
        self.stop_motion()
        self.origin=self.pos()
        gap=self.badge.width()+6 if self.badge.isVisible() else 0
        self.dest=self.bound(QPoint(toast.x()-self.width()-12-gap,toast.y()+18),toast.screen())
        if self.pinned or self.screen()!=toast.screen() or (self.origin-self.dest).manhattanLength()<35:
            self.exercise()
        else:
            self.run_to(True)

    def wander(self):
        if self.pinned or self.drag is not None:
            return
        if self.menu.isVisible() or (self.panel and self.panel.isVisible()) or self.owner.companion.schedule.focusing():
            self.schedule()
            return
        if self.motion in SCENES or self.motion=="groom":
            self.stop_motion()
        if self.motion=="burrow":
            self.rest.start(150)
            return
        self.origin=self.pos()
        screen=QApplication.screenAt(self.anchor) or QApplication.primaryScreen()
        area=screen.availableGeometry()
        for _ in range(24):
            target=QPoint(random.randint(area.left(),max(area.left(),area.right()-self.width()+1)),
                          random.randint(area.top(),max(area.top(),area.bottom()-self.height()+1)))
            self.dest=self.bound(target,screen)
            if abs(self.origin.x()-self.dest.x())>max(92,abs(self.origin.y()-self.dest.y())*1.6):
                break
        self.run_to(False)

    def run_to(self,visit):
        self.rest.stop()
        self.step.setInterval(42)
        self.motion="run"
        self.visiting=visit
        self.phase=0
        self.envelope=0
        self.finish_at=self.dest
        self.pad=(round(self.height()*1320/1191)-self.width())//2
        self.setFixedWidth(round(self.height()*1320/1191))
        self.origin=self.bound(self.origin-QPoint(self.pad,0))
        self.dest=self.bound(self.dest-QPoint(self.pad,0))
        self.move(self.origin)
        delta=self.dest-self.origin
        length=math.hypot(delta.x(),delta.y())
        self.hops=max(2,min(14,round(length/(self.height()*.95))))
        self.stride=abs(delta.x())*1191/(self.height()*self.hops)
        self.travel_ms=self.hops*530+260
        self.elapsed.start()
        self.step.start()
        self.update()
        if not visit:
            self.schedule()

    def advance(self):
        if self.motion=="groom":
            self.phase=self.elapsed.elapsed()/1000
            if self.phase>=6.4:
                self.stop_motion()
            self.update()
            return
        if self.motion=="burrow":
            self.burrow.tick()
            return
        if self.motion in SCENES:
            self.phase=self.elapsed.elapsed()/1000
            if not self.automatic and self.phase>=SCENES[self.motion]:
                self.stop_motion()
            self.update()
            return
        if self.motion=="lift":
            self.phase=self.elapsed.elapsed()/2100
            if self.phase>=3:
                self.stop_motion()
                self.schedule()
            self.update()
            return
        if self.motion!="run":
            return
        t=min(1,self.elapsed.elapsed()/self.travel_ms)
        ramp=260/self.travel_ms
        edge=min(t,1-t)
        d=edge*edge/(2*ramp) if edge<ramp else edge-ramp/2
        d/=1-ramp
        progress=d if t<.5 else 1-d
        self.envelope=min(1,edge/ramp)
        self.phase=progress*self.hops
        p=self.origin+(self.dest-self.origin)*progress
        self.move(self.bound(p,QApplication.screenAt(self.origin)))
        self.update()
        if t>=1:
            self.stop_motion()
            self.move(self.finish_at)
            if self.visiting:
                self.exercise()
            elif self.owner.settings["Random kitty activities"]:
                self.activity.start(1)

    def expression(self):
        if self.pose=="idle":
            self.pose=random.choice(["blink","smile","wink","blink"])
            self.mood.start(240 if self.pose=="blink" else 1650)
        else:
            self.pose="idle"
            self.mood.start(random.randint(9000,24000))
        self.update()

    def mousePressEvent(self,event):
        self.stop_motion()
        self.schedule()
        if event.button()==Qt.LeftButton:
            self.before_clock=None
            self.rest.stop()
            self.drag=event.globalPosition().toPoint()-self.pos()
            self.pose="wink"
            self.mood.stop()
            self.update()
        elif event.button()==Qt.RightButton:
            self.menu.popup(event.globalPosition().toPoint())

    def mouseMoveEvent(self,event):
        if self.drag is not None:
            point=event.globalPosition().toPoint()
            self.move(self.bound(point-self.drag,QApplication.screenAt(point)))

    def mouseReleaseEvent(self,event):
        if self.drag is not None and event.button()==Qt.LeftButton:
            self.drag=None
            self.anchor=self.pos()
            self.save()
            self.pose="smile"
            self.mood.start(1300)
            self.update()
            self.schedule()

    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform)
        if self.pix.isNull():
            self.owner.windowIcon().paint(p,self.rect())
            return
        if self.motion=="burrow":
            self.burrow.draw_pet(p)
            return
        # Positions are in the original sticker's coordinate space.
        scale=self.height()/1191
        p.scale(scale,scale)
        if self.motion=="run":
            left=self.dest.x()<self.origin.x()
            if not self.art.run(p,self.phase,left):
                draw_run(p,self.pix,self.phase,left,self.stride,self.envelope)
            return
        if self.motion in SCENES and self.art.activity(p,self.motion,self.phase):
            return
        p.translate(-222,0)
        if self.motion=="groom":
            self.art.lick(p,self.phase)
            return
        if self.motion in SCENES:
            scene(p,self.pix,self.motion,self.phase)
            return
        if self.motion:
            draw(p,self.pix,self.motion,self.phase,self.motion=="run" and self.dest.x()<self.origin.x())
            return
        p.drawPixmap(QRectF(0,0,1321,1191),self.pix,QRectF(self.pix.rect()))
        if self.pose=="idle":
            return
        for side,(x,y) in enumerate(((575,480),(819,393))):
            p.save()
            p.translate(x,y)
            p.rotate(-19)
            if self.pose!="wink" or side==0:
                gradient=QLinearGradient(0,-80,0,85)
                gradient.setColorAt(0,QColor("#eacdc5"))
                gradient.setColorAt(1,QColor("#fff2ed"))
                p.setBrush(gradient)
                p.setPen(Qt.NoPen)
                p.drawEllipse(QRectF(-93,-81,186,162))
                p.setPen(QPen(QColor("#2a1212"),21,Qt.SolidLine,Qt.RoundCap))
                p.setBrush(Qt.NoBrush)
                curve=QPainterPath()
                curve.moveTo(-57,6)
                curve.quadTo(0,42 if self.pose=="blink" else -64,57,6)
                p.drawPath(curve)
            if self.pose!="blink":
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(255,113,143,155))
                p.drawEllipse(QRectF(-54,72,108,41))
            p.restore()

    def closeEvent(self,event):
        self.groom.stop()
        self.burrow.wait.stop()
        self.burrow.close()
        self.activity.stop()
        self.breaks.stop()
        self.thought.timer.stop()
        self.thought.close()
        self.badge.close()
        if self.panel:
            self.panel.close()
        self.step.stop()
        self.rest.stop()
        self.mood.stop()
        super().closeEvent(event)
