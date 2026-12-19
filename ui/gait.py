"""A side-on kitten bound, drawn in 1320 x 1191 sticker units."""
from math import sin, cos, tau
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QColor, QPainterPath, QPen, QLinearGradient

INK="#361d29"

def fur(y,h,far=False):
    g=QLinearGradient(0,y,0,y+h)
    for t,c in [(0,"#966a65"),(.28,"#c99e91"),(.64,"#eac7b7"),(.69,"#fff0e6"),(1,"#fff9f2")]:
        g.setColorAt(t,QColor(c).darker(122 if far else 100))
    return g

def line(p,path,color,width):
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor(color),width,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
    p.drawPath(path)

def oval(p,x,y,w,h,fill,edge=0):
    p.setPen(QPen(QColor(INK),edge) if edge else Qt.NoPen)
    p.setBrush(QColor(fill) if isinstance(fill,str) else fill)
    p.drawEllipse(QRectF(x-w/2,y-h/2,w,h))

def paw(p,x,y,angle,far):
    p.save()
    p.translate(x,y)
    p.rotate(angle)
    oval(p,8,0,154,94,"#dbc1ba" if far else "#fff5ee",13)
    for dx in (14,44):
        seam=QPainterPath(QPointF(dx,39))
        seam.quadTo(dx+9,24,dx+3,14)
        line(p,seam,"#b5837c",6)
    p.restore()

def leg(p,joint,phase,front,far,stride):
    # During contact the foot travels backward by exactly the distance
    # the animal advances. The return stroke folds up under the belly.
    u=(phase-(.48 if front else 0)-(.125 if far else 0))%1
    contact=.27
    anchor=873 if front else 465
    spread=min(187,stride*contact/2)
    if u<contact:
        dx=spread*(1-2*u/contact)
        rise=0
        angle=0
    else:
        v=(u-contact)/(1-contact)
        dx=-spread*cos(tau*v/2)
        rise=sin(v*tau/2)**1.35
        angle=(30 if front else 45)*sin(tau*v)
    x=anchor+dx+(22 if far else -18)
    y=1101-158*rise-(24 if far else 0)
    sx,sy=joint
    bend=(-1 if front else 1)*(70+75*rise)
    path=QPainterPath(QPointF(sx,sy))
    path.cubicTo(sx+bend,sy+65,x+(-57 if front else 48),y-101,x,y-18)
    width=108 if front else 141
    line(p,path,INK,width+25)
    p.setPen(QPen(fur(sy-95,max(180,y-sy+76),far),width,Qt.SolidLine,Qt.RoundCap))
    p.drawPath(path)
    paw(p,x,y,angle,far)

def bound(p,pix,phase,left,stride,blend):
    p.save()
    blend=blend*blend*(3-2*blend)
    if blend<.24:
        # Gather before pushing off, then settle after landing.
        p.translate(0,blend*83)
        p.drawPixmap(QRectF(-7,0,1321,1191),pix,QRectF(pix.rect()))
        p.restore()
        return
    if left:
        p.translate(1320,0)
        p.scale(-1,1)
    a=tau*phase
    # Two suspension phases per stride. Shoulders compress on forepaw impact.
    wave=cos(2*(a-.99))
    back=802+44*wave+38*cos(a-.88)
    chest=800+44*wave-38*cos(a-.88)
    stretch=cos(a-2.92)
    rump=467-40*stretch+80*(1-blend)
    shoulder=840+32*stretch-68*(1-blend)
    oval(p,681,1149,691+75*wave,52,QColor(48,22,39,42))
    tail=QPainterPath(QPointF(rump,back))
    tail.cubicTo(190,back+74,252,472+86*sin(a-.85),99,584+108*sin(a-1.66))
    line(p,tail,INK,146)
    line(p,tail,"#c69a8b",119)
    for t in (.37,.60,.82):
        point=tail.pointAtPercent(t)
        p.save()
        p.translate(point)
        p.rotate(-tail.angleAtPercent(t))
        oval(p,0,0,48,117,"#976c67")
        p.restore()
    tip=tail.pointAtPercent(1)
    oval(p,tip.x(),tip.y(),115,115,"#ffe6d6")
    leg(p,(rump,back),phase,False,True,stride)
    leg(p,(shoulder,chest),phase,True,True,stride)
    torso=QPainterPath(QPointF(rump,back-160))
    torso.cubicTo(rump+134,back-174-48*max(0,-stretch),shoulder-63,chest-114,shoulder,chest-157)
    torso.cubicTo(shoulder+196,chest-155,shoulder+185,chest+172,shoulder,chest+158)
    torso.cubicTo(shoulder-105,chest+157,rump+140,back+101,rump,back+153)
    torso.cubicTo(rump-203,back+171,rump-230,back-132,rump,back-160)
    p.setBrush(fur(back-180,340))
    p.setPen(QPen(QColor(INK),17))
    p.drawPath(torso)
    p.save()
    p.setClipPath(torso)
    for x in (rump-74,rump+3,rump+84):
        stripe=QPainterPath(QPointF(x-34,back-200))
        stripe.quadTo(x-15,back-89,x+61,back-54)
        stripe.quadTo(x+12,back-128,x+28,back-200)
        p.fillPath(stripe,QColor("#916660"))
    p.restore()
    leg(p,(rump,back+30),phase,False,False,stride)
    oval(p,rump,back+14,172,173,fur(back-171,352))
    leg(p,(shoulder,chest+28),phase,True,False,stride)
    oval(p,shoulder,chest+12,144,146,fur(chest-171,345))
    # Keep the headset, face, whiskers and bell from the supplied sticker.
    p.translate(666+blend*(197+16*stretch), 704+blend*(chest-737+18*sin(a-.55)))
    p.rotate(blend*(10+4*sin(a-1)))
    size=1-.164*blend
    p.scale(size,size)
    p.translate(-665,-702)
    clip=QPainterPath(QPointF(195,0))
    for x,y in ((1130,0),(1130,628),(870,628),(830,663),(766,710),
                (756,783),(678,783),(660,717),(563,687),(405,711),(195,704)):
        clip.lineTo(x,y)
    clip.closeSubpath()
    p.setClipPath(clip)
    p.drawPixmap(QRectF(0,0,1321,1191),pix,QRectF(pix.rect()))
    p.restore()
