"""Short, timer-driven activities for the headset kitten."""
from math import sin,cos,tau
from PySide6.QtCore import Qt,QRectF,QPointF,QTimer
from PySide6.QtGui import QColor,QPainter,QPen,QPainterPath,QLinearGradient,QFont
from PySide6.QtWidgets import QWidget
from ui.gait import oval,line,INK

SCENES={"work":14,"nap":21,"juice":10}

def shade(top,bottom,y,h):
    g=QLinearGradient(0,y,0,y+h)
    g.setColorAt(0,QColor(top))
    g.setColorAt(1,QColor(bottom))
    return g

def rounded(p,x,y,w,h,r,fill,edge=12):
    p.setPen(QPen(QColor(INK),edge) if edge else Qt.NoPen)
    p.setBrush(QColor(fill) if isinstance(fill,str) else fill)
    p.drawRoundedRect(QRectF(x,y,w,h),r,r)

def stroke(p,coords,color,width):
    path=QPainterPath(QPointF(*coords[0]))
    for x,y in coords[1:]:
        path.lineTo(x,y)
    line(p,path,color,width)

def paw(p,x,y):
    oval(p,x,y,145,108,"#fff0e8",13)
    for i in (-18,18):
        stroke(p,[(x+i,y+27),(x+i+2,y+43)],"#b8857f",7)

def head(p,pix,x,y,angle,scale,eyes):
    p.save()
    p.translate(x,y)
    p.rotate(angle)
    p.scale(scale,scale)
    p.translate(-665,-702)
    cut=QPainterPath(QPointF(190,0))
    for a,b in [(1130,0),(1130,625),(873,625),(825,675),(763,711),(756,783),
                (677,783),(660,720),(564,686),(405,705),(190,704)]:
        cut.lineTo(a,b)
    cut.closeSubpath()
    p.setClipPath(cut)
    p.drawPixmap(QRectF(0,0,1321,1191),pix,QRectF(pix.rect()))
    if eyes!="open":
        for ex,ey in [(575,480),(819,393)]:
            p.save()
            p.translate(ex,ey)
            p.rotate(-19)
            oval(p,0,0,192,166,shade("#eacdc5","#ffefe9",-80,160))
            if eyes=="down":
                oval(p,0,18,122,93,"#fffaff",9)
                oval(p,1,27,88,76,"#392558")
                oval(p,-6,26,62,62,"#130f24")
                oval(p,-20,14,24,24,"#ffffff")
                stroke(p,[(-63,-3),(57,-15)],INK,14)
            else:
                arc=QPainterPath(QPointF(-56,0))
                arc.quadTo(0,54,56,0)
                line(p,arc,INK,20)
            oval(p,0,83,91,30,QColor(255,127,143,145))
            p.restore()
    p.restore()

def nap(p,pix,t):
    breath=sin(t*tau/3.8)
    # Soft beanbag with a raised back and a curved seam around the seat.
    oval(p,658,822,861,680,shade("#ffb4da","#d95698",520,600),17)
    oval(p,643,820,673,488,"#a53c7c")
    oval(p,731,889,581,367,shade("#b88c82","#ffe6d2",710,330),15)
    head(p,pix,593,903+10*breath,-15,.79,"shut")
    oval(p,672,1013,852,308,shade("#ffb4db","#df559d",858,275),16)
    seam=QPainterPath(QPointF(300,1000))
    seam.cubicTo(455,1146,884,1167,1046,987)
    line(p,seam,"#af367e",10)
    paw(p,548,937+4*breath)
    paw(p,703,945+4*breath)
    for i in range(3):
        u=(t/3+i/3)%1
        p.save()
        p.setOpacity(min(1,u*5,(1-u)*5))
        p.translate(819+175*u,414-314*u)
        p.rotate(10*sin(t*2+i))
        r=25+23*u
        z=[(-r,-r),(r,-r),(-r,r),(r,r)]
        stroke(p,z,"#39244d",32)
        stroke(p,z,"#ddc5ff",17)
        p.restore()

def laptop(p,pix,t):
    glance=max(0,min(1,(1.13-abs((t%6.4)-4.7))*5))
    typing=sin(t*tau*2)*(1-glance)
    head(p,pix,651-33*glance,699-55*glance+5*typing,12-18*glance,.89,
         "open" if glance>.6 else "down")
    rounded(p,351,1033,645,90,40,"#65577d")
    for i in (-1,1):
        paw(p,654+i*161,826+39*i*typing)
    p.save()
    p.translate(632,927)
    p.rotate(-4)
    rounded(p,-328,-87,654,283,36,shade("#b6adfb","#7462ae",-83,265),17)
    rounded(p,-297,-64,590,19,9,"#d6cfff",0)
    rounded(p,-357,169,713,54,23,"#e7dcff",13)
    heart=QPainterPath(QPointF(0,134))
    heart.cubicTo(-162,40,-44,-22,0,37)
    heart.cubicTo(44,-22,162,40,0,134)
    p.fillPath(heart,QColor("#fff1fb"))
    p.restore()

def drink(p,pix,t):
    sip=(1-cos(t*tau/3.3))*.5
    y=830-65*sip
    head(p,pix,643,679+18*sip,3+4*sip,.9,"shut" if sip>.72 else "open")
    # The articulated straw bends from the rim up to the kitten's mouth.
    oval(p,708,535+18*sip,98,91,"#fff1e9")
    oval(p,708,543+18*sip,41,31,"#742039")
    path=[(768,y+22),(768,606),(708,543+18*sip)]
    stroke(p,path,INK,42)
    stroke(p,path,"#ff629e",24)
    oval(p,887,y,156,156,"#ff922c",12)
    oval(p,887,y,130,130,"#fff0ad")
    for i in range(6):
        stroke(p,[(887,y),(887+58*cos(i*tau/6),y+58*sin(i*tau/6))],"#ff9e38",11)
    rounded(p,555,y,348,308,55,shade("#fff9de","#ffa94b",y,300),16)
    level=25+85*t/SCENES["juice"]
    rounded(p,572,y+level,314,290-level,36,shade("#ffca38","#ff7738",y,284),0)
    rounded(p,535,y-17,385,48,19,"#fff8f0")
    rounded(p,605,y+60,23,107,11,"#fff2d4",0)
    for i in range(3):
        u=(t*.8+i*.33)%1
        oval(p,690+48*i,y+261-u*123,22,22,"#fff5bd")
    paw(p,539,y+145)
    paw(p,908,y+153)

def scene(p,pix,kind,t):
    if kind=="nap":
        nap(p,pix,t)
        return
    oval(p,665,912,518,484,shade("#b88680","#f4d5be",663,450),18)
    oval(p,664,890,350,404,"#fff3ec")
    paw(p,481,1105)
    paw(p,844,1105)
    if kind=="work":
        laptop(p,pix,t)
    else:
        drink(p,pix,t)

def position_cloud(widget,pet):
    area=pet.screen().availableGeometry()
    center=pet.geometry().center().x()
    x=max(area.left(),min(area.right()-widget.width()+1,center-widget.width()//2))
    widget.tail=max(12,min(widget.width()-12,center-x))
    widget.below=pet.y()-area.top()<widget.height()
    y=pet.y()+pet.height() if widget.below else pet.y()-widget.height()
    widget.move(x,max(area.top(),min(area.bottom()-widget.height()+1,y)))
    widget.update()

def paint_cloud(widget,frame=12):
    p=QPainter(widget)
    p.setRenderHint(QPainter.Antialiasing)
    w,h=widget.width(),widget.height()-24
    p.setPen(QPen(QColor(248,254,255,225),1.5))
    p.setBrush(QColor(189,230,255,218))
    for i in range(min(frame,2)):
        y=6+i*12
        x=widget.tail+(w/2-widget.tail)*.11*i
        p.drawEllipse(QPointF(x,y if widget.below else h+24-y),3+2*i,3+2*i)
    if frame<3:
        return
    p.translate(0,24 if widget.below else 0)
    scale=min(1,(frame-2)/6)
    p.translate(w*(1-scale)/2,h*(1-scale)/2)
    p.scale(scale,scale)
    cloud=QPainterPath()
    cloud.moveTo(25,h*.7)
    cloud.cubicTo(-9,h*.64,-3,h*.29,w*.16,h*.3)
    cloud.cubicTo(w*.16,12,w*.28,3,w*.36,15)
    cloud.cubicTo(w*.42,-4,w*.60,-2,w*.66,16)
    cloud.cubicTo(w*.76,4,w*.86,16,w*.86,h*.32)
    cloud.cubicTo(w+6,h*.32,w+5,h*.72,w*.9,h*.74)
    cloud.cubicTo(w*.9,h-3,w*.78,h+1,w*.7,h-11)
    cloud.cubicTo(w*.61,h+2,w*.42,h+2,w*.33,h-10)
    cloud.cubicTo(w*.22,h+1,18,h-6,25,h*.7)
    cloud.closeSubpath()
    gradient=QLinearGradient(0,0,0,h)
    gradient.setColorAt(0,QColor(230,248,255,232))
    gradient.setColorAt(1,QColor(168,220,255,216))
    p.setBrush(gradient)
    p.drawPath(cloud)
    return p

class Thought(QWidget):
    def __init__(self,pet):
        super().__init__(None,Qt.Tool|Qt.FramelessWindowHint|Qt.WindowStaysOnTopHint|
                        Qt.WindowDoesNotAcceptFocus|Qt.WindowTransparentForInput)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.pet=pet
        self.setFixedSize(218,104)
        self.tail=96
        self.below=False
        self.frame=0
        self.timer=QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.advance)

    def place(self):
        position_cloud(self,self.pet)

    def pop(self):
        self.frame=0
        self.place()
        self.show()
        self.timer.start(65)

    def advance(self):
        self.frame+=1
        if self.frame>12:
            self.hide()
            return
        self.update()
        self.timer.start(12000 if self.frame==12 else 65)

    def paintEvent(self,event):
        p=paint_cloud(self,self.frame)
        if p:
            font=QFont("Segoe UI")
            font.setPixelSize(15)
            font.setBold(True)
            p.setFont(font)
            p.setPen(QColor("#16476b"))
            p.drawText(QRectF(0,5,self.width(),80),Qt.AlignCenter,"Take a little rest ♡")
