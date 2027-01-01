"""Small, interruptible UI transitions. No animation changes the input hit boxes."""
import ctypes
from PySide6.QtCore import Qt, QEvent, QRectF, QEasingCurve, QVariantAnimation
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QWidget, QLabel, QGraphicsOpacityEffect


def enabled():
    flag = ctypes.c_int(1)
    ctypes.windll.user32.SystemParametersInfoW(0x1042,0,ctypes.byref(flag),0)
    return bool(flag.value)


def tween(parent, duration, update):
    anim = QVariantAnimation(parent)
    anim.setDuration(duration)
    anim.setEasingCurve(QEasingCurve.Type.OutCubic)
    anim.valueChanged.connect(update)
    return anim


def play(anim, start, end):
    anim.stop()
    if enabled() and start != end:
        anim.setStartValue(float(start))
        anim.setEndValue(float(end))
        anim.start()
    else:
        anim.valueChanged.emit(float(end))


class Feedback(QWidget):
    """Paint a soft hover outline and an expanding highlight at the press location."""
    def __init__(self, button):
        super().__init__(button)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self.amount, self.pulse = 0., 1.
        self.focus = button.rect().center()
        self.hover = tween(self,145,self.tint)
        self.wave = tween(self,360,self.ripple)
        self.setGeometry(button.rect())
        button.installEventFilter(self)
        button.pressed.connect(self.press)

    def eventFilter(self, button, event):
        kind = event.type()
        if kind == QEvent.Type.Resize:
            self.setGeometry(button.rect())
        elif kind == QEvent.Type.Enter and button.isEnabled():
            play(self.hover,self.amount,1)
        elif kind == QEvent.Type.Leave:
            play(self.hover,self.amount,0)
        elif kind == QEvent.Type.MouseButtonPress:
            self.focus = event.position().toPoint()
        elif kind == QEvent.Type.Hide:
            self.wave.stop()
            self.hover.stop()
            self.amount, self.pulse = 0., 1.
        return False

    def press(self):
        if not self.parentWidget().underMouse():
            self.focus = self.rect().center()
        play(self.wave,0,1)

    def tint(self,value):
        self.amount = value
        self.update()

    def ripple(self,value):
        self.pulse = value
        self.update()

    def paintEvent(self,event):
        if not self.amount and self.pulse >= 1:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(118,138,255,int(28*self.amount)))
        p.drawRoundedRect(self.rect(),9,9)
        if self.pulse < 1:
            from PySide6.QtGui import QPainterPath
            clip = QPainterPath()
            clip.addRoundedRect(QRectF(self.rect()),9,9)
            p.setClipPath(clip)
            p.setBrush(QColor(145,167,255,int(135*(1-self.pulse))))
            radius = int(5 + self.width()*self.pulse)
            p.drawEllipse(self.focus,radius,radius)
        p.end()


def transition(widget, distance=18):
    """Fade the previous page over the interactive new one."""
    if not widget.isVisible() or not enabled():
        return
    previous = widget.findChild(QLabel, "previousFrame", Qt.FindChildOption.FindDirectChildrenOnly)
    if previous:
        previous.hide()
        previous.deleteLater()
    image = widget.grab()
    cover = QLabel(widget,objectName="previousFrame")
    cover.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    cover.setPixmap(image)
    cover.setGeometry(widget.rect())
    opacity = QGraphicsOpacityEffect(cover)
    cover.setGraphicsEffect(opacity)
    cover.show()
    cover.raise_()
    def update(progress):
        opacity.setOpacity(1-progress)
        cover.move(0, round(-distance*progress))
    motion = tween(cover,190,update)
    motion.finished.connect(cover.deleteLater)
    play(motion,0,1)
