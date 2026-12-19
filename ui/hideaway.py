"""A small click-through burrow. No animation ticks during the hidden interval."""
import math
import random
from PySide6.QtCore import Qt,QPoint,QPointF,QRectF,QTimer
from PySide6.QtGui import QPainter,QColor,QPen,QLinearGradient,QPainterPath
from PySide6.QtWidgets import QWidget

class Burrow(QWidget):
    def __init__(self,pet):
        super().__init__(None,Qt.Tool|Qt.FramelessWindowHint|Qt.WindowStaysOnTopHint|
                         Qt.WindowDoesNotAcceptFocus|Qt.WindowTransparentForInput)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.pet=pet
        self.wait=QTimer(self)
        self.wait.setSingleShot(True)
        self.wait.setTimerType(Qt.PreciseTimer)
        self.wait.timeout.connect(self.emerge)
        self.opening=0
        self.depth=0
        self.tilt=0

    def begin(self,slot_ms=0):
        p=self.pet
        if p.drag is not None or p.motion in ("run","burrow") or p.owner.companion.toast.isVisible():
            return
        p.stop_motion()
        p.activity.stop()
        self.slot_ms=slot_ms
        if not slot_ms:
            p.rest.stop()
        p.thought.hide()
        p.thought.timer.stop()
        p.motion="burrow"
        self.start=p.pos()
        self.returning=False
        self.depth=self.tilt=self.opening=0
        h=p.height()
        self.setFixedSize(round(h*1.32),round(h*.51))
        area=p.screen().availableGeometry()
        direction=1 if p.x()<area.center().x() else -1
        dx=direction*random.randint(h,3*h)
        if p.pinned:
            dx=0
        margin=(self.width()-p.width())//2
        x=max(area.left()+margin,min(self.start.x()+dx,area.right()-p.width()-margin))
        y=max(area.top()+round(h*.65),min(self.start.y(),area.bottom()-h-self.height()//3))
        self.target=p.bound(QPoint(x,y),p.screen())
        self.move(self.target.x()-margin,self.target.y()+h-round(self.height()*.60))
        self.show()
        p.raise_()
        p.elapsed.start()
        p.step.start(42)
        self.tick()

    def tick(self):
        p=self.pet
        ms=p.elapsed.elapsed()
        # Opening, arcing leap, descent below the lip, then closing.
        t=max(0,min(1850,1850-ms*.74 if self.returning else ms*.74))
        self.opening=min(1,t/350,(1850-t)/350)
        u=max(0,min(1,(t-330)/760))
        ease=u*u*(3-2*u)
        base=self.start+(self.target-self.start)*ease
        base.setY(base.y()-round(4*u*(1-u)*p.height()*.55))
        self.tilt=(1 if self.target.x()>self.start.x() else -1)*13*math.sin(math.tau*u)
        self.depth=min(1,max(0,(t-1090)/375))**1.5
        p.move(p.bound(base,p.screen()))
        p.update()
        self.update()
        if ms>=2500:
            self.hide()
            p.step.stop()
            if self.returning:
                scheduled=bool(self.slot_ms)
                p.motion=None
                p.stop_motion()
                if scheduled and p.owner.settings["Random kitty activities"]:
                    p.activity.start(400)
                elif not scheduled:
                    p.schedule()
            else:
                p.hide()
                self.wait.start(60000)

    def emerge(self):
        if self.pet.motion!="burrow":
            return
        self.wait.stop()
        self.returning=True
        self.show()
        self.pet.show()
        self.pet.raise_()
        self.pet.elapsed.start()
        self.pet.step.start(42)
        self.tick()

    def cancel(self):
        self.wait.stop()
        self.hide()
        self.pet.move(self.pet.bound(self.start))
        self.pet.show()

    def draw_pet(self,painter):
        p=self.pet
        if self.depth>=1:
            return
        if self.depth>0:
            painter.setClipRect(QRectF(0,0,p.width(),p.height()*.975))
        painter.translate(p.width()/2,p.height()*(.5+self.depth))
        painter.rotate(self.tilt)
        painter.scale(1-.29*self.depth,1)
        painter.translate(-p.width()/2,-p.height()/2)
        painter.scale(p.height()/1191,p.height()/1191)
        painter.drawPixmap(QRectF(-222,0,1321,1191),p.pix,QRectF(p.pix.rect()))

    def paintEvent(self,event):
        if self.opening<=0:
            return
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.translate(self.width()/2,self.height()*.60)
        p.scale(self.width()/132*self.opening,self.height()/51*self.opening)
        p.setPen(Qt.NoPen)
        for w,h,c in [(124,32,"#6335a455"),(114,28,"#3e215c"),(109,24,"#e2aeff")]:
            p.setBrush(QColor(c))
            p.drawEllipse(QRectF(-w/2,-h/2,w,h))
        g=QLinearGradient(0,-10,0,10)
        g.setColorAt(0,QColor("#100b26"))
        g.setColorAt(1,QColor("#603a87"))
        p.setBrush(g)
        p.drawEllipse(QRectF(-50,-10,100,20))
        p.setPen(QPen(QColor("#fff4ff"),2,Qt.SolidLine,Qt.RoundCap))
        p.drawArc(QRectF(-54,-12,108,24),212*16,97*16)
        p.setPen(Qt.NoPen)
        for x,y,r in ((-49,-14,6),(42,-18,7),(57,-8,3),(-33,-23,3)):
            path=QPainterPath(QPointF(x,y-r))
            for a,b in [(1,0),(0,1),(-1,0),(0,-1)]:
                path.quadTo(x,y,x+r*a,y+r*b)
            p.fillPath(path,QColor("#ffdf97" if x<0 else "#a4ffeb"))
