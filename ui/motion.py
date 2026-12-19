"""Articulated kitten. Draw only during running and lifting, in sticker coordinates."""
import math
from PySide6.QtCore import Qt,QRectF,QPointF
from PySide6.QtGui import QColor,QPainterPath,QPen,QLinearGradient

def draw(p,pix,mode,phase,left):
    p.save()
    if left:
        p.translate(1349,0)
        p.scale(-1,1)
    angle=phase*math.tau
    swing=math.sin(angle)
    running=mode=="run"
    ink=QColor("#321c2b")
    def gradient(a,b):
        g=QLinearGradient(0,a,0,b)
        g.setColorAt(0,QColor("#ac817a"))
        g.setColorAt(.58,QColor("#dfb9ac"))
        g.setColorAt(1,QColor("#fff2e7"))
        return g
    def oval(x,y,w,h,color,stroke=15):
        p.setPen(QPen(ink,stroke) if stroke else Qt.NoPen)
        p.setBrush(QColor(color) if isinstance(color,str) else color)
        p.drawEllipse(QRectF(x-w/2,y-h/2,w,h))
    def limb(a,b,c,width,color):
        path=QPainterPath(QPointF(*a))
        path.quadTo(*b,*c)
        p.setBrush(Qt.NoBrush)
        for paint,size in ((ink,width+26),(QColor(color),width)):
            p.setPen(QPen(paint,size,Qt.SolidLine,Qt.RoundCap))
            p.drawPath(path)
    def foot(x,y):
        oval(x,y,161,97,"#fff0e6")
        p.setPen(QPen(QColor("#a87971"),8))
        for dx in (-21,21):
            p.drawLine(int(x+dx),int(y+18),int(x+dx),int(y+41))
    def weight(x,y):
        p.setPen(QPen(QColor("#31223a"),40,Qt.SolidLine,Qt.RoundCap))
        p.drawLine(int(x-102),int(y),int(x+102),int(y))
        for sign in (-1,1):
            p.setPen(QPen(ink,13))
            p.setBrush(QColor("#ac80fa"))
            p.drawRoundedRect(QRectF(x+sign*96-30,y-64,60,128),18,18)
            p.setPen(QPen(QColor("#e8cbff"),10))
            p.drawLine(int(x+sign*96-10),int(y-40),int(x+sign*96-10),int(y-10))
    bounce=abs(math.cos(angle))*26 if running else 0
    hip=903-bounce
    limb((570,hip),(320,hip+120),(319,hip-104+56*swing),91,"#c29288")
    for i in (-1,1):
        stride=i*swing if running else 0
        x=665+100*i+stride*184
        y=1117-abs(stride)*55-(max(0,i*math.cos(angle-.65))*130 if running else 0)
        limb((663+83*i,hip),(x+46,1010),(x,y-12),119,"#c69687" if i<0 else "#edcabe")
        foot(x+21,y)
    oval(663,hip-95,365,419,gradient(650,1000))
    oval(673,hip-56,220,301,"#ffefe6",0)
    # Each front paw moves opposite the hind leg on its side.
    for i in (-1,1):
        if running:
            x=670+i*199-i*swing*97
            y=hip-59+i*math.cos(angle)*95
        else:
            x=664+i*287
            y=790+122*math.cos(angle)
        limb((667+i*120,hip-146),(668+i*211,hip+40),(x,y),105,"#efd1bd")
        if not running:
            weight(x,y)
        oval(x,y,128,114,"#fff2e9")
        oval(x,y+6,53,37,"#fa9ba4",0)
    p.save()
    p.translate(670,hip-190)
    p.rotate((4*swing if running else 2*swing))
    p.scale(.84,.84)
    p.translate(-665,-702)
    clip=QPainterPath()
    clip.moveTo(200,0)
    for point in ((1130,0),(1130,630),(890,626),(848,626),(822,684),
                  (761,715),(753,783),(679,784),(663,717),(569,685),(208,716)):
        clip.lineTo(*point)
    clip.closeSubpath()
    p.setClipPath(clip)
    p.drawPixmap(QRectF(0,0,1321,1191),pix,QRectF(pix.rect()))
    p.restore()
    p.restore()
