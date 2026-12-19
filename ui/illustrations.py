"""Small, hand-timed cel animations. Coordinates are in atlas pixels."""
import math
from pathlib import Path
from PySide6.QtCore import QPointF,QRectF,Qt
from PySide6.QtGui import QPixmap,QPainterPath,QColor,QPen

ART=Path(__file__).resolve().parent.parent/"art"

class Illustrations:
    def __init__(self):
        self.running=QPixmap(str(ART/"stride.png"))
        self.poses=QPixmap(str(ART/"activities.png"))
        self.groom=QPixmap(str(ART/"groom.png"))

    def lick(self,p,t):
        # Raise paw, three spaced licks, then look up before settling.
        i=0
        if 1.1<t<5.25:
            beat=(t-1.1)%1.5
            i=2 if .42<=beat<.96 else 1
        p.drawPixmap(QRectF(266,0,818,1191),self.groom,QRectF(i*144,0,144,216))

    def run(self,p,phase,left):
        if self.running.isNull():
            return False
        # Landing and takeoff hold longer than the suspended frames.
        u=phase%1
        index=sum(u>=end for end in (.17,.33,.49,.66,.84))
        p.save()
        if left:
            p.translate(1320,0)
            p.scale(-1,1)
        p.scale(1320/216,1320/216)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(43,23,56,42))
        p.drawEllipse(QRectF(41,184,140,10))
        source=QRectF(index%3*216,index//3*216+8,216,188)
        p.drawPixmap(QRectF(0,6,216,188),self.running,source)
        p.restore()
        return True

    def activity(self,p,kind,t):
        if self.poses.isNull():
            return False
        p.save()
        p.scale(1191/209,1191/209)
        if kind=="work":
            beat=t%18
            look=12.5<=beat<16
            typing=beat<5 or 7.6<=beat<11.8
            i=2 if look else int(t*1.55)%2 if typing else 0
            # Keep the front edge of the keyboard registered to one position.
            p.drawPixmap(QRectF(0,14,209,192),self.poses,QRectF(i*209,0,209,192))
            if look:
                sparkle(p,169,85,6+2*math.sin(t*2))
            elif typing:
                tap=(t*.78)%1
                p.setOpacity(1-tap)
                stroke(p,[(133,133-6*tap),(137,128-6*tap)],"#ffe28f",2.7)
                stroke(p,[(129,131-6*tap),(128,126-6*tap)],"#fff1cf",2.7)
        elif kind=="nap":
            # Drowsy yawn, settling into the cushion, then quiet sleep.
            beat=t%24
            i=2 if 2.2<=t<5 else 1 if 5<=beat<17 else 0
            p.drawPixmap(QRectF(1,1,207,206),self.poses,QRectF(i*209+1,196,207,206))
            for j in range(2):
                u=(t/7+j*.5)%1
                p.save()
                p.setOpacity(min(1,5*u,5*(1-u)))
                p.translate(167+29*u,63-51*u)
                p.rotate(12*math.sin(t+j))
                r=4+3*u
                z=[(-r,-r),(r,-r),(-r,r),(r,r)]
                stroke(p,z,"#4a2857",5)
                stroke(p,z,"#ffefff",2.6)
                p.restore()
        else:
            beat=t%15
            i=0 if beat<4 or beat>=11.5 else 1 if beat<9 else 2
            p.drawPixmap(QRectF(5,0,199,209),self.poses,QRectF(209*i+5,405,199,217))
            if i==1:
                for j in range(3):
                    u=(t*.45+j/3)%1
                    p.setOpacity(math.sin(math.pi*u))
                    p.setPen(Qt.NoPen)
                    p.setBrush(QColor("#fff8db"))
                    p.drawEllipse(QPointF(131+j*6,177-26*u),2,2)
            elif i==2:
                sparkle(p,40,66,5+2*math.cos(t*2))
        p.restore()
        return True

def stroke(p,pts,color,width):
    shape=QPainterPath(QPointF(*pts[0]))
    for x,y in pts[1:]:
        shape.lineTo(x,y)
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor(color),width,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
    p.drawPath(shape)

def sparkle(p,x,y,r):
    path=QPainterPath(QPointF(x,y-r))
    for a,b in [(1,0),(0,1),(-1,0),(0,-1)]:
        path.quadTo(x,y,x+r*a,y+r*b)
    p.setPen(QPen(QColor("#b95275"),1))
    p.setBrush(QColor("#ffe28f"))
    p.drawPath(path)
