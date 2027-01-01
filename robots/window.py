"""The window: the robot in its room on the left, buttons and scripts on the right."""
import codecs
import io
import os
import re
import sys
import tempfile
import threading
import time
import traceback
from pathlib import Path
import mujoco
import numpy as np
from PySide6.QtCore import QFileSystemWatcher, QPointF, QProcess, QProcessEnvironment, QRect, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import (QColor, QFont, QIcon, QImage, QKeySequence, QPainter, QPainterPath, QPen, QPixmap, QShortcut,
                           QSyntaxHighlighter, QTextCharFormat, QTextCursor, QTextFormat)
from PySide6.QtWidgets import (QApplication, QButtonGroup, QComboBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
                               QPlainTextEdit, QPushButton, QScrollArea, QSizePolicy, QStyle, QStyleOptionComboBox, QTabWidget, QToolButton, QTextEdit,
                               QVBoxLayout, QWidget)
from robots import FILES, HOME, language, motion
from robots.artist import LARGEST, Choice
from robots.brain import OFF, SCRIPT, SOFT, STANDS, Brain
from robots.eyes import FAR, RAYS
from robots.gestures import GESTURES
from robots.lab import Lab
from robots.language import tr
from robots.link import PORT, Hub
from robots.looks import SOLID
from robots.maps import MAPS
from robots.mapping import Mapping, Survey

LESSONS = HOME / "lessons"
AHEAD, BACK, LEFT, RIGHT, TURN_LEFT, TURN_RIGHT = (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)
# By the number of the key, which stays the same while Korean is switched on
KEYS = {0x57: AHEAD, 0x53: BACK, 0x41: LEFT, 0x44: RIGHT, 0x51: TURN_LEFT, 0x45: TURN_RIGHT, 0x26: AHEAD, 0x28: BACK,
        0x25: TURN_LEFT, 0x27: TURN_RIGHT}
STYLE = """
* { font-family: 'FONT', 'Segoe UI'; font-size: 10pt; color: #202d46; }
#window, #page, QTabWidget::pane { background: #f5f7fb; }
#top, #transport, #rail { background: #ffffff; }
#top { border-bottom: 1px solid #dee4ee; }
#rail { border-right: 1px solid #e1e6ef; }
#transport { border-top: 1px solid #e1e6ef; }
QLabel#brand { font: 700 14pt 'Segoe UI'; letter-spacing: -0.4px; }
QLabel#model, QPushButton#model { color: #4d53ba; font: 700 9pt 'Segoe UI'; background: #eceeff; border-radius: 6px; padding: 4px 9px; }
QLabel#head { color: #172541; font-weight: 700; font-size: 12pt; padding: 3px 0; }
QLabel#small { color: #566581; font-size: 9pt; }
QLabel#readout { background: #e7ecfa; padding: 10px; border-radius: 9px; color: #334887; font-weight: 600; }
QLabel#tip { background: #e9eef9; color: #48597b; font-size: 9pt; padding: 12px; border-radius: 10px; }
QToolButton { color: #485773; padding: 6px 0; border-radius: 12px; background: transparent; font-size: 9pt; font-weight: 600; }
QToolButton:hover { background: #f0f4fb; }
QToolButton:checked { color: #4045cb; background: #e9ecff; }
QPushButton { background: #fff; border: 1px solid #dbe1ec; border-radius: 9px; padding: 9px 7px; font-weight: 600; }
QPushButton:hover { color: #3e40ba; background: #eef0ff; border-color: #adb7f8; }
QPushButton:focus { border-color: #656ce1; }
QPushButton:checked, QPushButton:pressed { color: white; background: #5056d9; border-color: #5056d9; }
QPushButton:disabled { color: #8490a5; background: #e9edf4; border-color: #e4e8ef; }
QPushButton#main, QPushButton#pause { background: #4954d9; border: 1px solid #4954d9; color: white; padding: 9px 12px; }
QPushButton#main:hover, QPushButton#pause:hover { background: #363cc3; }
QPushButton#pause:checked { background: #166d5a; border-color: #166d5a; }
QPushButton#stop, QPushButton#record:checked { background: #bb3e55; border-color: #bb3e55; color: white; }
QPushButton#way { background: white; border: 1px solid #d3dbe9; border-bottom: 3px solid #c9d3e4; border-radius: 11px; font: 600 13pt 'Segoe UI'; color: #324374; padding: 11px; }
QPushButton#way:hover { background: #eef1ff; }
QPushButton#way:pressed, QPushButton#way[held="true"] { background: #4f58d9; color: white; border-color: #363cc3; }
QPushButton#gesture { text-align: left; padding: 9px 4px 9px 11px; }
QLabel#key { font: 600 9pt 'Consolas'; color: #5a6882; background: #f0f3f8; border-radius: 5px; }
QPushButton#place { color: #586781; background: transparent; border: none; padding: 8px 15px; }
QPushButton#place:hover, QPushButton#quiet:hover { background: #eef1ff; color: #4049bd; }
QPushButton#place:checked { color: #3e45bc; background: #e8edff; }
QPushButton#quiet { color: #435472; background: transparent; border: none; padding: 7px; }
QPushButton#danger { color: #ad284a; border-color: #eccdd9; }
QPushButton#danger:hover { background: #ffe6ec; }
QTabWidget::pane { border: none; }
QComboBox, QLineEdit { background: white; border: 1px solid #d1d9e6; border-radius: 8px; padding: 9px 11px; selection-background-color: #4954d9; }
QComboBox:focus, QLineEdit:focus, QPlainTextEdit:focus { border-color: #6266d9; }
QComboBox::drop-down { border: none; width: 26px; }
QComboBox#language { padding: 6px 10px; }
QComboBox QAbstractItemView { background: #ffffff; color: #202d46; border: 1px solid #dde3ee; selection-background-color: #e8edff; selection-color: #3037ab; outline: 0; }
QPlainTextEdit { background: #152137; color: #e9eef9; border: 1px solid #152137; border-radius: 10px; padding: 10px;
                 font-family: 'Cascadia Mono', Consolas, 'FONT'; selection-background-color: #435d90; }
QProgressBar { border: 0; background: #d3dbe9; border-radius: 3px; }
QProgressBar::chunk { background: #4858cd; border-radius: 3px; }
QScrollBar { background: transparent; border: 0; }
QScrollBar:vertical { width: 9px; }
QScrollBar:horizontal { height: 9px; }
QScrollBar::handle { background: #afbad0; border-radius: 4px; margin: 1px; }
QScrollBar::handle:vertical { min-height: 30px; }
QScrollBar::handle:horizontal { min-width: 30px; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: none; }
QToolTip { background: #152137; color: #eff5ff; border: none; padding: 6px; }
"""


DARK = """
* { color: #e5ecfa; }
#window, #page, QTabWidget::pane { background: #121927; }
#top, #transport, #rail { background: #0c1220; border-color: #26324a; }
QLabel#brand, QLabel#head { color: #f4f6ff; }
QLabel#model, QPushButton#model, QLabel#readout, QLabel#tip { color: #bfcaff; background: #202d49; }
QLabel#small { color: #aabbd4; }
QLabel#key { color: #ced9f3; background: #101b2d; }
QToolButton, QPushButton#place, QPushButton#quiet { color: #c6d1eb; }
QToolButton:hover, QPushButton#place:hover, QPushButton#quiet:hover { background: #202e49; color:white; }
QToolButton:checked, QPushButton#place:checked { color: #d2daff; background: #2b3863; }
QPushButton, QPushButton#way { color:#edf1fc; background:#202c40; border-color:#32435c; }
QPushButton:hover, QPushButton#way:hover { color: white; background:#2c3c58; border-color:#7886df; }
QPushButton:pressed, QPushButton:checked, QPushButton#way:pressed, QPushButton#way[held="true"],
QPushButton#main, QPushButton#pause { color:white; background:#505acb; border-color:#666fdd; }
QPushButton#main:hover, QPushButton#pause:hover { background:#626cdd; }
QPushButton#pause:checked { background:#14664f; border-color:#369b81; }
QPushButton#danger { color:#ffadbe; border-color:#78425a; }
QPushButton#danger:hover, QPushButton#stop, QPushButton#record:checked { color:white; background:#a03656; }
QPushButton:disabled, QPushButton#main:disabled { background:#182134; color:#8190ac; border-color:#29364c; }
QComboBox, QComboBox QAbstractItemView, QLineEdit, QPlainTextEdit { color:#edf2ff; background:#091222; border-color:#35455e; selection-background-color:#414e9c; selection-color:white; }
QScrollBar::handle { background:#4a5d79; }
QProgressBar { background:#283753; }
QProgressBar::chunk { background:#96a4ff; }
"""


def glyph(name):
    """Draw the small toolbar icons on a 24-unit grid."""
    lines = {
        "map": [[(2,5),(9,2),(15,5),(22,2),(22,19),(15,22),(9,19),(2,22),(2,5)],
                [(9,2),(9,19)],[(15,5),(15,22)]],
        "control": [[(8,5),(16,5),(20,8),(22,17),(20,20),(16,16),(8,16),(4,20),(2,17),(4,8),(8,5)],
                    [(6,10),(10,10)],[(8,8),(8,12)],[(15,11),(15.3,11)],[(17,9),(17.3,9)]],
        "code": [[(7,6),(1,12),(7,18)],[(17,6),(23,12),(17,18)],[(14,3),(10,21)]],
        "ai": [[(12,2),(15,9),(22,12),(15,15),(12,22),(9,15),(2,12),(9,9),(12,2)]],
        "reset": [[(3,4),(3,10),(9,10)],[(3,10),(7,5),(13,4),(18,6),(21,11),(20,16),(16,20),(10,21),(5,18)]],
        "camera": [[(2,7),(7,7),(9,4),(15,4),(17,7),(22,7),(22,20),(2,20),(2,7)]],
        "panel": [[(2,4),(22,4),(22,20),(2,20),(2,4)],[(15,4),(15,20)]],
    }
    pix = QPixmap(48, 48)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    painter.scale(2, 2)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(QColor("#7481e9"), 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    for line in lines[name]:
        path = QPainterPath(QPointF(*line[0]))
        for point in line[1:]:
            path.lineTo(*point)
        painter.drawPath(path)
    if name == "camera":
        painter.drawEllipse(QPointF(12,13), 4, 4)
    painter.end()
    return QIcon(pix)


def pose_icon(number):
    """A jointed figure showing each gesture, in the same order as the hotkeys."""
    poses = (
        ((5,20,4,26), (25,11,24,4)),
        ((11,20,14,25), (20,20,24,25)),
        ((7,10,4,4), (25,10,28,4)),
        ((7,16,15,11), (25,16,17,11)),
        ((6,18,5,25), (22,18,30,16)),
        ((6,18,5,25), (24,8,26,2)),
        ((3,13,6,19), (29,13,26,19)),
        ((5,14,6,7), (27,14,26,7)),
    )
    image = QPixmap(64,64)
    image.fill(Qt.GlobalColor.transparent)
    pen = QPainter(image)
    pen.setRenderHint(QPainter.RenderHint.Antialiasing)
    pen.scale(2,2)
    pen.setPen(QPen(QColor("#7481e9"), 2.3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    pen.setBrush(QColor("#cdd6ff"))
    x = 21 if number == 2 else 16
    pen.drawEllipse(QPointF(x,6),3.5,3.5)
    pen.drawLine(x,12,16,21)
    pen.drawLine(16,21,11,29)
    pen.drawLine(16,21,21,29)
    for a,b,c,d in poses[number-1]:
        pen.drawLine(x,12,a,b)
        pen.drawLine(a,b,c,d)
    pen.end()
    return QIcon(image)


class View(QWidget):
    """The picture is drawn in memory, see artist.py, so that text and buttons can lie on top of it."""
    def __init__(self, brain, choice):
        super().__init__()
        self.brain, self.robot, self.choice, self.artist, self.laser = brain, None, choice, None, False
        self.camera, self.face, self.option = mujoco.MjvCamera(), mujoco.MjvCamera(), mujoco.MjvOption()
        self.option.geomgroup[:] = 0            # what a click can hit: the robot and the simple shapes of things
        self.option.geomgroup[[1, SOLID]] = 1
        self.option.flags[mujoco.mjtVisFlag.mjVIS_STATIC] = 0       # but not the walls: the camera may stand behind one
        self.sharp, self.took = 1., []
        self.ways = {}
        self.held, self.grip, self.ring = [], None, (QPointF(), 0.)
        self.cached_frame = None
        self.toast, self.toasted = "", 0.
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMinimumSize(480, 420)
        self.help = QPushButton(self, objectName="main", clicked=self.rescue)
        self.help.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.help.hide()
        self.repaint_timer = QTimer(self, interval=16, timerType=Qt.TimerType.PreciseTimer, timeout=self.update)
        self.repaint_timer.start()
        QTimer(self, interval=100, timeout=self.steer).start()

    # Picture

    def prepare(self):
        """Every map is a model of its own, and the graphics card has to know its shapes."""
        self.artist, robot = self.artist or self.choice.artist(), self.brain.robot
        self.artist.prepare(robot.model)
        self.robot, self.still, self.scene = robot, mujoco.MjData(robot.model), mujoco.MjvScene(robot.model, maxgeom=1000)
        self.camera.azimuth, self.camera.elevation, self.camera.distance = robot.map.view
        self.camera.lookat = *robot.data.qpos[:2], .78
        self.face.type, self.face.fixedcamid = mujoco.mjtCamera.mjCAMERA_FIXED, robot.model.camera("eyes").id
        self.sharp, self.took = 1., []

    def shoot(self, width, height, head=False):
        """From outside or through the head camera. The robot goes on while a copy of it is drawn."""
        if self.robot is not self.brain.robot:
            self.prepare()
        with self.brain.lock:
            mujoco.mj_copyData(self.still, self.robot.model, self.robot.data)
        if not head:
            self.camera.lookat[:2] += (self.still.qpos[:2] - self.camera.lookat[:2]) * .12
        return self.artist.shoot(self.still, self.face if head else self.camera, width, height)

    def beams(self, painter):
        """The laser of the robot: green where there is room, red where something is close."""
        with self.brain.lock:
            ranges, yaw, start = self.brain.eyes.ranges(), self.robot.angles[2], np.array([*self.robot.data.qpos[:2], .2])
        for angle, far in zip(RAYS, ranges):
            way, near = np.array([np.cos(yaw + angle), np.sin(yaw + angle), 0]), 1 - far / FAR
            ends = self.spot(start + .22 * way), self.spot(start + max(far, .22) * way)
            if all(ends):
                painter.setPen(QPen(QColor.fromRgbF(.3 + .7 * near, .95 - .75 * near, .35, .75), 2.5))
                painter.drawLine(*ends)

    def frame(self, width, height):
        # Keep the scene pixels only during a pause. Text and user feedback still update.
        if self.robot is not self.brain.robot:
            self.prepare()
        key = None
        if self.brain.paused and self.robot is self.brain.robot:
            with self.brain.lock:
                data, camera = self.robot.data, self.camera
                if np.max(np.abs(data.qpos[:2] - camera.lookat[:2])) < .0001:
                    key = (self.robot, width, height, camera.azimuth, camera.elevation, camera.distance,
                           camera.lookat.tobytes(), data.qpos.tobytes(), data.mocap_pos.tobytes(),
                           data.mocap_quat.tobytes(), self.robot.model.geom_rgba.tobytes())
                    if self.cached_frame and key == self.cached_frame[0]:
                        return self.cached_frame[1]
        self.cached_frame = None
        start = time.perf_counter()
        pixels = self.shoot(width, height)
        if key is not None:
            # shoot() interpolates lookat, so use its final value.
            self.cached_frame = (key[:6] + (self.camera.lookat.tobytes(),) + key[7:], pixels)
        else:
            self.took.append(time.perf_counter() - start)
            if len(self.took) == 40:
                self.sharp, self.took = max(.5, self.sharp - .25 * (np.median(self.took) > .03)), []
        return pixels

    def reset_camera(self):
        self.camera.azimuth, self.camera.elevation, self.camera.distance = self.brain.robot.map.view
        self.camera.lookat = *self.brain.robot.data.qpos[:2], .78
        self.setFocus()
        self.update()

    def paintEvent(self, event):
        ratio = self.devicePixelRatioF()
        ratio *= min(1, LARGEST[0] / (self.width() * ratio), LARGEST[1] / (self.height() * ratio)) * self.sharp
        width, height = int(self.width() * ratio), int(self.height() * ratio)
        interval = 50 if self.brain.paused and not self.grip else 16
        if self.repaint_timer.interval() != interval:
            self.repaint_timer.setInterval(interval)
        pixels = self.frame(width, height)
        painter = QPainter(self)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        painter.drawImage(self.rect(), QImage(pixels.data, width, height, 3 * width, QImage.Format.Format_RGB888))
        if self.laser:
            self.beams(painter)
        self.write(painter, self.still.geom_xpos[self.robot.head] + (0, 0, .16))
        painter.end()

    def write(self, painter, head):
        brain, now = self.brain, time.monotonic()
        colour, state = self.state()
        self.label(painter, state, 16, 16, dot=colour)
        if task := brain.robot.map.task:
            alone = tr("AI 자동 실행 중 ({}/{})", brain.right, brain.tries)
            colour, doing = {"show": ("#ff5a50", tr("데모 녹화 중")), "try": ("#5b9dff", alone)}.get(brain.study, (None, tr("미션")))
            self.label(painter, f"{doing}: {tr(task)}", 16, 58, dot=colour)
        self.label(painter, tr("외부 통신 없음 · 이 PC 안에서만"), self.width() - 16, 16, faint=True, right=True)
        hint = tr("WASD 걷기 · QE 회전 · 드래그 시점 · 휠 줌 · 로봇이나 물건 클릭 밀기")
        self.label(painter, hint, 16, self.height() - (66 if self.width() < 600 else 46), faint=True)
        if brain.notes:
            self.toast, self.toasted = brain.notes.popleft(), now
        if self.toast and now - self.toasted < 7:
            self.label(painter, self.toast, self.width() / 2, self.height() - 100, centre=True)
        where, passed = self.ring
        if now - passed < .45:
            part = (now - passed) / .45
            painter.setPen(QPen(QColor(255, 196, 92, int(230 * (1 - part))), 4))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(where, 10 + 34 * part, 10 + 34 * part)
        if brain.speech and brain.now < brain.spoken and (spot := self.spot(head)):
            self.bubble(painter, brain.speech, spot)
        help = ""
        if brain.mode == SCRIPT and brain.robot.hanging:
            help = tr("줄을 풀고 바닥에 내려놓기  (G)")
        elif brain.mode in (SOFT, OFF) or brain.robot.fallen:
            help = tr("일으켜 세우기  (R)")
        if help != self.help.text():
            self.help.setText(help)
            self.help.adjustSize()
            self.help.setVisible(bool(help))
        self.help.move((self.width() - self.help.width()) // 2, self.height() - 170)

    def rescue(self):
        brain = self.brain
        if brain.mode == SCRIPT and brain.robot.hanging:
            with brain.lock:
                brain.robot.lower()
        else:
            brain.get_up()

    def state(self):
        brain = self.brain
        if brain.paused:
            return "#ffc45c", tr("일시 정지")
        if brain.mode == SCRIPT:
            return "#5b9dff", tr("스크립트가 모터를 움직이는 중")
        if brain.mode in (SOFT, OFF):
            return "#ff7a70", tr("모터 꺼짐" if brain.mode == OFF else "힘을 뺀 상태")
        speed, turn = np.hypot(*brain.mean[:2]), brain.goal[2]
        doing = tr(GESTURES[brain.gesture.name][0]) if brain.gesture else tr("팔은 스크립트가") if brain.arms else ""
        walking = tr("걷는 중 {:.1f} m/s", speed) if brain.goal[:2].any() else tr("도는 중") if turn else "" if doing else tr("서 있음")
        return "#58d68d", " · ".join(filter(None, (walking, doing)))

    def label(self, painter, text, x, y, dot=None, faint=False, right=False, centre=False):
        painter.setFont(QFont(language.font(), 9 if faint else 11))
        wide = min(painter.fontMetrics().horizontalAdvance(text) + 26 + (16 if dot else 0), self.width() - 32)
        lines = painter.boundingRect(QRect(0, 0, int(wide) - 24, 200), Qt.TextFlag.TextWordWrap, text)
        box = QRectF(x - (wide if right else wide / 2 if centre else 0), y, wide, lines.height() + 12)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(16, 20, 28, 130 if faint else 205))
        painter.drawRoundedRect(box, 9, 9)
        if dot:
            painter.setBrush(QColor(dot))
            painter.drawEllipse(QPointF(box.x() + 16, box.center().y()), 5, 5)
        painter.setPen(QColor("#b9c3d6" if faint else "#f2f5fb"))
        painter.drawText(box.adjusted(28 if dot else 13, 6, -12, -6), Qt.TextFlag.TextWordWrap, text)

    def bubble(self, painter, text, tip):
        painter.setFont(QFont(language.font(), 12))
        size = painter.boundingRect(QRect(0, 0, 280, 400), Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, text).size()
        box = QRectF(0, 0, size.width() + 34, size.height() + 22)
        box.moveCenter(QPointF(tip.x(), tip.y() - 18 - box.height() / 2))
        box.moveLeft(max(10, min(box.left(), self.width() - box.width() - 10)))
        box.moveTop(max(56, box.top()))
        shape, tail = QPainterPath(), QPainterPath(QPointF(tip.x() - 9, box.bottom() - 4))
        shape.addRoundedRect(box, 14, 14)
        tail.lineTo(tip.x(), box.bottom() + 13)
        tail.lineTo(tip.x() + 9, box.bottom() - 4)
        painter.fillPath(shape.united(tail), QColor(250, 251, 255, 240))
        painter.setPen(QColor("#1a1f29"))
        painter.drawText(box, Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, text)

    def spot(self, point):
        """Where a point of the room lies on this widget."""
        camera = self.camera
        a, b = np.radians((camera.azimuth, camera.elevation))
        ahead, right = np.array([np.cos(a) * np.cos(b), np.sin(a) * np.cos(b), np.sin(b)]), np.array([np.sin(a), -np.cos(a), 0])
        way = point - camera.lookat + camera.distance * ahead
        depth = way @ ahead
        if depth < .1:
            return None
        scale = self.height() / 2 / np.tan(np.radians(self.robot.model.vis.global_.fovy / 2)) / depth
        return QPointF(self.width() / 2 + way @ right * scale, self.height() / 2 - way @ np.cross(right, ahead) * scale)

    # Mouse and keys

    def mousePressEvent(self, event):
        self.setFocus()
        place, angle, robot = event.position(), np.radians(self.camera.azimuth), self.robot
        found = np.zeros(3), *np.zeros((3, 1), np.int32)
        mujoco.mjv_updateScene(robot.model, self.still, self.option, None, self.camera, mujoco.mjtCatBit.mjCAT_ALL, self.scene)
        body = mujoco.mjv_select(robot.model, self.still, self.option, self.width() / self.height(),
                                 place.x() / self.width(), 1 - place.y() / self.height(), self.scene, *found)
        own = 0 < body < robot.hook
        if event.button() == Qt.MouseButton.LeftButton and (own or body > robot.hook and robot.model.body_jntnum[body]):
            hard = bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier)
            newtons = (130, 260)[hard] if own else robot.model.body_mass[body] * (14, 28)[hard]
            self.brain.push(np.cos(angle), np.sin(angle), newtons, body=None if own else body)
            self.ring = place, time.monotonic()
        else:
            self.grip = place

    def mouseMoveEvent(self, event):
        if self.grip:
            way, self.grip = event.position() - self.grip, event.position()
            self.camera.azimuth -= way.x() * .35
            self.camera.elevation = np.clip(self.camera.elevation - way.y() * .3, -85, 4)

    def mouseReleaseEvent(self, event):
        self.grip = None

    def wheelEvent(self, event):
        self.camera.distance = np.clip(self.camera.distance * .9 ** (event.angleDelta().y() / 120), 1.2, 12)

    def keyPressEvent(self, event):
        key = event.nativeVirtualKey()
        if event.isAutoRepeat():
            return
        if key in KEYS:
            self.held.append(KEYS[key])
            self.steer()
        elif key == 0x4D:
            self.window().select_page(3)
        elif key == 0x43:
            self.reset_camera()
        elif key == 0x52:
            self.brain.get_up()
        elif key == 0x47 and self.brain.robot.hanging:
            self.rescue()
        elif key == 0x20:
            self.window().pause.click()
        elif 0 <= key - 0x31 < len(GESTURES):
            self.window().gesture(list(GESTURES)[key - 0x31])
        else:
            super().keyPressEvent(event)

    def keyReleaseEvent(self, event):
        if not event.isAutoRepeat() and (way := KEYS.get(event.nativeVirtualKey())) in self.held:
            self.held.remove(way)

    def focusOutEvent(self, event):
        self.held.clear()

    def steer(self):
        """While a key or an arrow is held. The command ends on its own soon after."""
        for way, button in self.ways.items():
            pressed = way in self.held
            if bool(button.property("held")) != pressed:
                if pressed and not button.isDown():
                    button.feedback_layer.press()
                button.setProperty("held", pressed)
                button.style().polish(button)
                button.update()
        if self.held:
            fast = QApplication.keyboardModifiers() & Qt.KeyboardModifier.ShiftModifier
            speed = np.clip(np.sum(self.held, 0), -1, 1) * ((1, .3, .6) if fast else (.5, .25, .5))
            self.brain.move(*speed, .25)


class Picker(QComboBox):
    """With the arrow that a style sheet takes away."""
    def paintEvent(self, event):
        super().paintEvent(event)
        option, painter = QStyleOptionComboBox(), QPainter(self)
        self.initStyleOption(option)
        painter.setPen(QColor("#9aa7bd"))
        painter.drawText(self.style().subControlRect(QStyle.ComplexControl.CC_ComboBox, option, QStyle.SubControl.SC_ComboBoxArrow, self),
                         Qt.AlignmentFlag.AlignCenter, "▾")
        painter.end()


class Colours(QSyntaxHighlighter):
    RULES = [(re.compile(pattern), colour) for pattern, colour in (
        (r"\b(?:and|as|break|class|continue|def|elif|else|except|finally|for|from|global|if|import|in|is|lambda|not|or|"
         r"pass|raise|return|try|while|with|yield|None|True|False)\b", "#c792ea"),
        (r"\b\d+\.?\d*|\.\d+", "#f7a76c"), (r"\b\w+(?=\()", "#7fb0ff"),
        (r"'[^']*'|\"[^\"]*\"", "#a5d6a0"), (r"#.*", "#7d8aa3"))]

    def highlightBlock(self, text):
        for rule, colour in self.RULES:
            style = QTextCharFormat()
            style.setForeground(QColor(colour))
            for found in rule.finditer(text):
                self.setFormat(found.start(), found.end() - found.start(), style)


class Editor(QPlainTextEdit):
    def __init__(self):
        super().__init__(lineWrapMode=QPlainTextEdit.LineWrapMode.NoWrap)
        self.colours = Colours(self.document())
        self.textChanged.connect(lambda: self.mark(0))

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Tab and not self.textCursor().hasSelection():
            self.insertPlainText("    ")
        elif event.key() in (Qt.Key.Key_Tab, Qt.Key.Key_Backtab):
            self.indent(event.key() == Qt.Key.Key_Backtab)
        elif event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            line = self.textCursor().block().text()[:self.textCursor().positionInBlock()]
            space = line[:len(line) - len(line.lstrip())] + "    " * line.split("#")[0].rstrip().endswith(":")
            self.insertPlainText("\n" + space)
            self.ensureCursorVisible()
        else:
            super().keyPressEvent(event)

    def indent(self, back):
        """Moves the selected lines one step to the right, or back to the left."""
        cursor, find = self.textCursor(), self.document().findBlock
        first, last = find(cursor.selectionStart()).blockNumber(), find(max(cursor.selectionStart(), cursor.selectionEnd() - 1)).blockNumber()
        cursor.beginEditBlock()             # one Ctrl+Z takes back all of it
        for number in range(first, last + 1):
            line = QTextCursor(self.document().findBlockByNumber(number))
            text = line.block().text()
            if back:
                for _ in range(min(4, len(text) - len(text.lstrip(" ")))):
                    line.deleteChar()
            elif text:
                line.insertText("    ")
        cursor.endEditBlock()

    def mark(self, number):
        """The line where a script failed."""
        selections = []
        if number:
            cursor = QTextCursor(self.document().findBlockByNumber(number - 1))
            place = QTextEdit.ExtraSelection()
            place.cursor = cursor
            place.format.setBackground(QColor("#5a2a30"))
            place.format.setProperty(QTextFormat.Property.FullWidthSelection, True)
            selections = [place]
            self.setTextCursor(cursor)
        self.setExtraSelections(selections)


class Scripts(QWidget):
    """Lessons, own scripts and the examples of Unitree. Whatever is changed goes to the folder `my`."""
    MINE = HOME / "my"
    MOST = 40000            # letters of the output that are kept
    unsaved = {}            # path: code that could not be saved
    NEW = '"""내 코드"""\nfrom robots import G1\n\nrobot = G1()\nrobot.say("안녕!")\nrobot.walk(1)\n'

    def __init__(self, brain, path=None):
        super().__init__(objectName="page")
        self.brain, self.path, self.stopped, self.ran = brain, None, False, (None, None)
        self.fresh, self.letters = bytearray(), None        # output that is not shown yet, and what makes letters of it
        self.choice = Picker()
        self.editor, self.out = Editor(), QPlainTextEdit(readOnly=True, maximumBlockCount=2000)
        self.start = QPushButton(tr("▶  실행  (F5)"), objectName="main", clicked=self.toggle)
        new = QPushButton(tr("새로 만들기"), clicked=self.create)
        self.reset = QPushButton(tr("원래대로"), clicked=self.restore, toolTip=tr("고치기 전의 예제로 되돌립니다. Ctrl+Z로 취소할 수 있어요."))
        folder = QPushButton(tr("폴더 열기"), clicked=self.show_folder, toolTip=tr("다른 편집기로 고쳐서 저장해도 여기에 바로 나타납니다."))
        self.entry = QLineEdit(placeholderText=tr("스크립트가 물으면 여기에 쓰고 Enter"), returnPressed=self.answer)
        self.entry.hide()
        layout, row = QVBoxLayout(self), QHBoxLayout()
        layout.setContentsMargins(16, 14, 16, 16)
        layout.addWidget(self.choice)
        self.search = QLineEdit(placeholderText=tr("코드 찾기 · Enter로 다음 결과"), returnPressed=self.find_next)
        self.search_row = QWidget()
        find_bar = QHBoxLayout(self.search_row)
        find_bar.setContentsMargins(0, 0, 0, 0)
        find_bar.addWidget(self.search, 1)
        find_bar.addWidget(QPushButton(tr("다음"), clicked=self.find_next))
        find_bar.addWidget(QPushButton("×", accessibleName=tr("검색 닫기"), clicked=self.hide_search))
        self.search_row.hide()
        layout.addWidget(self.search_row)
        self.feedback = QLabel(objectName="small")
        self.feedback.setTextFormat(Qt.TextFormat.PlainText)
        tools = QHBoxLayout(spacing=3)
        self.feedback.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        tools.addWidget(self.feedback, 1)
        tools.addWidget(QPushButton(tr("찾기"), objectName="quiet", toolTip="Ctrl+F", clicked=self.open_search))
        tools.addWidget(QPushButton(tr("저장"), objectName="quiet", toolTip="Ctrl+S", clicked=self.save_now))
        layout.addLayout(tools)
        self.editor.document().modificationChanged.connect(self.show_status)
        for key, action in (("Ctrl+F", self.open_search), ("Ctrl+S", self.save_now),
                            ("F3", self.find_next), ("Escape", self.hide_search)):
            QShortcut(QKeySequence(key), self, action, context=Qt.ShortcutContext.WidgetWithChildrenShortcut)
        layout.addWidget(self.editor, 5)
        for button, stretch in ((self.start, 3), (self.reset, 2), (new, 2), (folder, 2)):
            row.addWidget(button, stretch)
        layout.addLayout(row)
        console = QHBoxLayout()
        self.expanded = True
        self.fold = QPushButton("▾  "+tr("실행 결과"),objectName="quiet",clicked=lambda:self.expand_output(not self.expanded))
        self.fold_motion = motion.tween(self,210,self.output_height)
        self.out.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Ignored)
        console.addWidget(self.fold)
        console.addStretch()
        console.addWidget(QPushButton(tr("출력 지우기"), objectName="quiet", clicked=self.out.clear))
        layout.addLayout(console)
        layout.addWidget(self.out, 2)
        layout.addWidget(self.entry)
        self.process = QProcess(self, readyReadStandardOutput=self.read, finished=self.finished)
        self.process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.watcher = QFileSystemWatcher(self, fileChanged=self.changed)
        QTimer(self, interval=100, timeout=lambda: self.fresh and self.tell()).start()
        self.fill()
        self.choice.activated.connect(lambda: self.load(Path(self.choice.currentData())))
        self.load(path if path and path.exists() else Path(self.choice.itemData(0)))
        self.choice.setCurrentIndex(self.choice.findData(str(self.path)))

    def expand_output(self, expanded):
        if self.expanded == expanded:
            return
        self.expanded = expanded
        self.fold.setText(("▾  " if expanded else "▸  ")+tr("실행 결과"))
        start = 0 if self.out.isHidden() else self.out.height()
        self.out.show()
        self.expanded_height = max(60,round((self.editor.height()+start)*2/7))
        motion.play(self.fold_motion,start,self.expanded_height if expanded else 0)

    def output_height(self, height):
        if self.expanded and height >= self.expanded_height:
            self.out.setMaximumHeight(16777215)
        else:
            self.out.setMaximumHeight(round(height))
        if not self.expanded and height <= 0:
            self.out.hide()

    def show_status(self, modified=False):
        if self.path:
            state = tr("저장 안 됨") if modified or self.path in self.unsaved else tr("저장됨")
            self.feedback.setToolTip(str(self.file))
            name = self.feedback.fontMetrics().elidedText(self.path.name, Qt.TextElideMode.ElideMiddle, 150)
            self.feedback.setText(f"{state}  ·  {name}")

    def save_now(self):
        self.save()
        if self.path not in self.unsaved:
            self.brain.note(tr("저장 완료 · {}", self.file.name))

    def open_search(self):
        self.search_row.show()
        selected = self.editor.textCursor().selectedText()
        if selected:
            self.search.setText(selected)
        self.search.selectAll()
        self.search.setFocus()

    def hide_search(self):
        if not self.search_row.isHidden():
            self.search_row.hide()
            self.editor.setFocus()

    def find_next(self):
        text = self.search.text()
        if not text:
            return self.open_search()
        if not self.editor.find(text):
            original = self.editor.textCursor()
            self.editor.moveCursor(QTextCursor.MoveOperation.Start)
            if not self.editor.find(text):
                self.editor.setTextCursor(original)
                self.brain.note(tr("검색 결과가 없습니다."))

    def fill(self, selected=None):
        lessons, official = sorted((LESSONS / language.now).glob("*.py")), sorted((FILES / "official").glob("*.py"))
        known = {path.name for path in official}
        self.choice.clear()
        for paths in (lessons, [path for path in sorted(self.MINE.glob("*.py")) if path.name not in known], official):
            if self.choice.count() and paths:
                self.choice.insertSeparator(self.choice.count())
            for path in paths:
                title = re.match(r'"""(.+?)"""', path.read_text(encoding="utf-8", errors="replace"))
                name = tr("공식 예제 · {}", path.stem) if path in official else f"{title[1]}  ({path.stem})" if title and \
                    path not in lessons else title[1] if title else path.stem
                self.choice.addItem(name, str(path))
        if selected:
            self.choice.setCurrentIndex(self.choice.findData(str(selected)))

    @property
    def own(self):
        """Where the changed copy belongs. A lesson has one in every language."""
        lesson = self.path.parent.parent == LESSONS
        return (self.MINE / self.path.parent.name if lesson else self.MINE) / self.path.name

    @property
    def file(self):
        """The changed copy, if there is one."""
        return self.own if self.own.exists() else self.path

    def load(self, path):
        if self.path:
            if self.file.exists():
                self.save()
            if not (self.file.exists() and path.exists()):          # one of them was deleted in the folder meanwhile
                self.fill()
                if not path.exists():
                    self.brain.note(tr("폴더에서 지워진 스크립트라 목록에서 뺐어요."))
                    path = self.path if self.path.exists() else Path(self.choice.itemData(0))
            self.choice.setCurrentIndex(self.choice.findData(str(path)))
        self.path = path
        self.editor.setPlainText(self.unsaved[path] if path in self.unsaved else self.file.read_text(encoding="utf-8", errors="replace"))
        self.watch()

    def watch(self):
        if self.watcher.files():
            self.watcher.removePaths(self.watcher.files())
        self.watcher.addPath(str(self.file))
        self.editor.document().setModified(self.path in self.unsaved)
        self.show_status(self.editor.document().isModified())
        self.reset.setEnabled(self.file != self.path or self.own != self.path and self.path in self.unsaved)

    def changed(self):
        """Another editor has saved the file. Some replace it, so it has to be watched again."""
        path = self.path
        QTimer.singleShot(100, lambda: self.path == path and self.reload())

    def reload(self):
        if self.editor.document().isModified() or self.path in self.unsaved:
            return
        if self.file.exists():
            text = self.file.read_text(encoding="utf-8", errors="replace")
            if text != self.editor.toPlainText():
                self.editor.setPlainText(text)
            self.watch()

    def save(self):
        text, own = self.editor.toPlainText(), self.own
        self.unsaved.pop(self.path, None)
        try:
            if own != self.path and text == self.path.read_text(encoding="utf-8", errors="replace"):
                own.unlink(missing_ok=True)         # the copy is no longer different
            elif not self.file.exists() or text != self.file.read_text(encoding="utf-8", errors="replace"):
                own.parent.mkdir(parents=True, exist_ok=True)
                own.write_text(text, encoding="utf-8")
        except OSError:
            self.unsaved[self.path] = text
            self.refused()
        self.watch()

    def refused(self):
        self.brain.note(tr("이 폴더에는 저장할 수 없어요. 프로그램 폴더를 다른 곳으로 옮겨 주세요. 고친 코드는 프로그램을 끄면 사라집니다."))

    def create(self):
        number = 1
        while (path := self.MINE / f"script{number}.py").exists():
            number += 1
        try:
            self.MINE.mkdir(exist_ok=True)
            path.write_text(tr(self.NEW), encoding="utf-8")
        except OSError:
            return self.refused()
        self.fill(path)
        self.load(path)
        self.editor.setFocus()

    def restore(self):
        self.editor.selectAll()
        self.editor.insertPlainText(self.path.read_text(encoding="utf-8"))
        self.save()

    def show_folder(self):
        if self.file.exists():
            self.save()
        os.startfile(self.file.parent)

    # Running

    def toggle(self):
        if self.process.state() != QProcess.ProcessState.NotRunning:
            self.stopped = True
            return self.process.kill()
        self.save()
        self.editor.mark(0)
        self.out.clear()
        self.fresh.clear()
        self.letters = io.IncrementalNewlineDecoder(codecs.getincrementaldecoder("utf-8")("replace"), True)
        self.ran = self.path, self.file
        if self.path in self.unsaved:
            self.spare = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
            self.ran = self.path, Path(self.spare.name) / self.path.name
            self.ran[1].write_text(self.unsaved[self.path], encoding="utf-8")
        if self.brain.mode != STANDS:
            self.brain.get_up()
        self.window().pause.setChecked(False)
        self.stopped = False
        surroundings = QProcessEnvironment.systemEnvironment()
        for name, value in (("PYTHONUTF8", "1"), ("PYTHONUNBUFFERED", "1"), ("ROBOTS_PORT", str(PORT)),
                            ("PYTHONDONTWRITEBYTECODE", "1"), ("ROBOTS_LANGUAGE", language.now)):
            surroundings.insert(name, value)
        self.process.setProcessEnvironment(surroundings)
        self.process.setWorkingDirectory(str(self.ran[1].parent))
        # The examples of Unitree want the name of a network. It does not matter here.
        self.process.start(str(Path(sys.executable).with_name("python.exe")), [str(self.ran[1]), "sim"])
        self.running(True)

    def running(self, on):
        if on:
            self.expand_output(True)
        self.start.setText(tr("■  멈추기  (F5)" if on else "▶  실행  (F5)"))
        self.start.setObjectName("stop" if on else "main")
        self.start.style().polish(self.start)
        self.entry.setVisible(on)

    def tell(self, text=""):
        """Shows the new output of the script, and this text behind it."""
        if self.fresh:
            text = self.letters.decode(bytes(self.fresh)) + text
            self.fresh.clear()
        self.out.moveCursor(QTextCursor.MoveOperation.End)
        self.out.insertPlainText(text[-self.MOST:])
        if (more := self.out.document().characterCount() - self.MOST) > 0:
            cursor = QTextCursor(self.out.document())
            cursor.setPosition(more, QTextCursor.MoveMode.KeepAnchor)
            cursor.removeSelectedText()
        self.out.ensureCursorVisible()

    def read(self):
        """Only takes it. A loop can print much faster than the window could show, so tell() comes 10 times a second."""
        self.fresh += self.process.readAllStandardOutput().data()
        if len(self.fresh) > 16 * self.MOST:
            del self.fresh[:-4 * self.MOST]

    def answer(self):
        self.process.write((self.entry.text() + "\n").encode())
        self.tell(self.entry.text() + "\n")
        self.entry.clear()

    def finished(self, code):
        self.running(False)
        self.brain.calm()
        self.tell()
        path, file = self.ran
        lines = re.findall(rf'File "{re.escape(str(file))}", line (\d+)', self.out.toPlainText())
        if self.stopped:
            self.tell(f"\n— {tr('멈췄어요')} —\n")
        elif code and lines:
            self.tell(f"\n— {tr('{}번째 줄에서 오류가 났어요. 바로 위의 마지막 줄이 이유입니다.', lines[-1])} —\n")
            if path == self.path:           # otherwise another script is open by now
                self.editor.mark(int(lines[-1]))
        else:
            self.tell(f"\n— {tr('끝')} —\n")

    def end(self):
        if self.file.exists():
            self.save()
        self.process.kill()
        self.process.waitForFinished(1000)


class Window(QWidget):
    def __init__(self, brain, choice):
        super().__init__(objectName="window")
        self.brain, self.view = brain, View(brain, choice)
        layout = QVBoxLayout(self, spacing=0)
        layout.setContentsMargins(0, 0, 0, 0)
        self.body = QHBoxLayout(spacing=0)
        layout.addLayout(self.body, 1)
        self.stage = QVBoxLayout(spacing=0)
        self.stage.addWidget(self.view, 1)
        self.body.addLayout(self.stage, 1)
        QShortcut(QKeySequence("F9"), self, self.toggle_panel, autoRepeat=False)
        QShortcut(QKeySequence("F5"), self, lambda: self.scripts.toggle(), autoRepeat=False)
        self.survey = Survey()
        self.visited_map = False
        self.theme_file = HOME / "my" / "theme.txt"
        try:
            self.dark = self.theme_file.read_text(encoding="ascii").strip()=="dark"
        except (OSError,UnicodeError):
            self.dark = False
        self.build()
        QTimer(self, interval=150, timeout=self.scan_map).start()
        for page in range(4):
            QShortcut(QKeySequence(f"Ctrl+{page + 1}"), self, lambda page=page: self.select_page(page))
        QTimer(self, interval=200, timeout=self.follow).start()
        room = self.screen().availableSize()
        self.resize(min(1320, room.width()), min(820, room.height() - 40))      # the title bar needs its part as well
        self.view.setFocus()

    def build(self, path=None):
        """The title and the right side in the language of now."""
        self.setWindowTitle(language.PROGRAM)
        self.apply_theme()
        self.side, self.tabs = QWidget(objectName="page"), QTabWidget()
        self.scripts, self.lab, self.places = Scripts(self.brain, path), Lab(self.view), QButtonGroup(self.side)
        self.side.setFixedWidth(444)
        self.top = QWidget(objectName="top")
        self.layout().insertWidget(0, self.top)
        self.top.setFixedHeight(60)
        column, row, tabs = QVBoxLayout(self.side, spacing=4), QHBoxLayout(self.top, spacing=5), self.tabs
        column.setContentsMargins(0, 0, 0, 0)
        row.setContentsMargins(18, 0, 18, 0)
        mark = QLabel()
        mark.setPixmap(icon().pixmap(34, 34))
        row.addWidget(mark)
        row.addSpacing(4)
        row.addWidget(QLabel("Physical AI", objectName="brand"))
        row.addSpacing(6)
        row.addWidget(QLabel("G1", objectName="model"), 0, Qt.AlignmentFlag.AlignVCenter)
        row.addStretch()
        for place in MAPS.values():
            button = QPushButton(tr(place.title), objectName="place", checkable=True, clicked=lambda _, name=place.name: self.go(name))
            button.setToolTip(place.task and tr("미션: {}", tr(place.task)))
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            button.setProperty("place", place.name)
            self.places.addButton(button)
            row.addWidget(button)
        row.addStretch()
        column.addWidget(tabs, 1)
        tabs.addTab(self.roll(self.controls()), tr("조종"))
        tabs.addTab(self.scripts, tr("코드"))
        tabs.addTab(self.roll(self.lab), "AI")
        self.mapping = Mapping(self.view, self.survey)
        tabs.addTab(self.roll(self.mapping), tr("지도"))
        tabs.tabBar().hide()
        self.rail = QWidget(objectName="rail")
        self.body.insertWidget(0, self.rail)
        nav = QVBoxLayout(self.rail, spacing=9)
        nav.setContentsMargins(8, 16, 8, 12)
        self.pages = QButtonGroup(self.rail)
        for page, name in enumerate(("control", "code", "ai", "map")):
            button = QToolButton(checkable=True)
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            button.setFixedSize(66, 65)
            button.setIcon(glyph(name))
            button.setIconSize(QSize(24,24))
            button.setText(tabs.tabText(page))
            button.setToolTip(f"{button.text()}  ·  Ctrl+{page + 1}")
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            self.pages.addButton(button, page)
            nav.addWidget(button)
        self.pages.idClicked.connect(self.select_page)
        self.pages.button(0).setChecked(True)
        nav.addStretch()
        self.scanning = QPushButton("LiDAR", objectName="model", clicked=lambda: self.select_page(3))
        self.scanning.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.scanning.setToolTip(tr("라이다 지도"))
        nav.addWidget(self.scanning)
        self.scanning.setVisible(self.survey.active)
        tabs.currentChanged.connect(self.turn_to)
        tongue = Picker(objectName="language")
        tongue.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        tongue.addItems(list(language.NAMES.values()))
        tongue.setCurrentText(language.NAMES[language.now])
        tongue.activated.connect(lambda index: self.speak(list(language.NAMES)[index]))
        self.theme = QPushButton(objectName="quiet",clicked=self.switch_theme)
        self.theme.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.theme.setText(tr("☀  라이트" if self.dark else "☾  다크"))
        row.addWidget(self.theme)
        row.addWidget(tongue)
        self.body.addWidget(self.side)
        self.transport = QWidget(objectName="transport")
        self.stage.addWidget(self.transport)
        bar = QHBoxLayout(self.transport, spacing=6)
        bar.setContentsMargins(12, 9, 12, 9)
        self.pause = QPushButton(tr("일시 정지  (Space)"), objectName="pause", checkable=True)
        self.pause.toggled.connect(self.hold)
        self.pause.setChecked(self.brain.paused)
        bar.addWidget(self.pause)
        bar.addStretch()
        camera = QPushButton(glyph("camera"), tr("시점 초기화  (C)"), clicked=self.view.reset_camera)
        reset = QPushButton(glyph("reset"), tr("맵 리셋"), clicked=lambda: self.brain.home())
        self.panel_button = QPushButton(glyph("panel"), tr("패널  F9"), clicked=self.toggle_panel)
        self.panel_button.setToolTip(tr("작업 패널 숨기기 / 표시 (F9)"))
        for button in (camera, reset, self.panel_button):
            button.setObjectName("quiet")
            bar.addWidget(button)
        for button in self.transport.findChildren(QPushButton):
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        for button in self.findChildren(QPushButton)+self.findChildren(QToolButton):
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            if not hasattr(button,"feedback_layer"):
                button.feedback_layer = motion.Feedback(button)
        self.follow()

    def apply_theme(self):
        self.setStyleSheet(STYLE.replace("FONT", language.font()) + (DARK if self.dark else ""))

    def switch_theme(self):
        for widget in (self.top,self.side,self.rail,self.transport):
            motion.transition(widget,0)
        self.dark = not self.dark
        self.apply_theme()
        self.theme.setText(tr("☀  라이트" if self.dark else "☾  다크"))
        try:
            self.theme_file.parent.mkdir(exist_ok=True)
            self.theme_file.write_text("dark" if self.dark else "light",encoding="ascii")
        except OSError:
            self.brain.note(tr("테마는 이번 실행에만 적용됩니다."))

    def toggle_panel(self):
        self.side.setVisible(self.side.isHidden())
        self.view.laser = not self.side.isHidden() and self.tabs.currentIndex() == 2
        self.view.setFocus()

    def select_page(self, page):
        self.side.show()
        if self.tabs.currentIndex() == page:
            self.turn_to(page)
        else:
            motion.transition(self.side, 22 if page > self.tabs.currentIndex() else -22)
            self.tabs.setCurrentIndex(page)

    @staticmethod
    def roll(page):
        """On a small screen the window may be lower than the page."""
        area = QScrollArea(widgetResizable=True, frameShape=QFrame.Shape.NoFrame)
        area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        area.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        area.setWidget(page)
        for part in (area.viewport(), page):            # the colour behind them can be seen
            part.setAutoFillBackground(False)
        return area

    def speak(self, name):
        """Another language. The picture asks for its texts every time, but the right side has to be made anew."""
        page, path, old = self.tabs.currentIndex(), self.scripts.path, self.side
        self.view.held.clear()
        self.scripts.end()
        language.use(name)
        hidden = old.isHidden()
        for widget in (old, self.transport, self.top, self.rail):
            widget.setParent(None)
            widget.deleteLater()
        self.build(LESSONS / name / path.name if path.parent.parent == LESSONS else path)
        self.tabs.setCurrentIndex(page)
        if hidden:
            self.toggle_panel()

    def go(self, name):
        """Making a map takes a second, and the window should not stand still meanwhile."""
        self.brain.note(tr("{} 맵을 불러오는 중이에요.", tr(MAPS[name].title)))
        threading.Thread(target=self.brain.enter, args=(name,), daemon=True, name="map").start()
        self.view.setFocus()

    def turn_to(self, page):
        """Another tab. The laser can be seen while the AI tab is open."""
        self.pages.button(page).setChecked(True)
        if page == 3:
            if not self.visited_map:
                self.visited_map = True
                self.survey.active = True
            self.scan_map()
        self.view.laser = page == 2
        (self.scripts.editor if page == 1 else self.view).setFocus()

    def scan_map(self):
        survey = self.survey
        changed = survey.epoch is not None and survey.epoch != self.brain.scene_id
        if changed:
            survey.clear()
        if survey.active and (not self.brain.paused or not survey.scans):
            survey.scan(self.brain)
        self.scanning.setVisible(survey.active)
        if self.tabs.currentIndex() == 3 or changed:
            self.mapping.refresh()

    def follow(self):
        """A script may have gone to another map."""
        for button in self.places.buttons():
            if button.property("place") == self.brain.robot.map.name and not button.isChecked():
                button.setChecked(True)

    def controls(self):
        page = QWidget(objectName="page")
        layout = QVBoxLayout(page, spacing=10)
        layout.setContentsMargins(20, 17, 20, 18)

        def section(title, buttons, columns):
            layout.addWidget(QLabel(title, objectName="head"))
            grid = QGridLayout(spacing=8)
            for i, button in enumerate(buttons):
                button.setFocusPolicy(Qt.FocusPolicy.NoFocus)       # the keys stay with the robot
                grid.addWidget(button, i // columns, i % columns)
            layout.addLayout(grid)

        ways = []
        for sign, way, hint in (("↶", TURN_LEFT, "왼쪽으로 돌기 (Q)"), ("↑", AHEAD, "앞으로 (W)"), ("↷", TURN_RIGHT, "오른쪽으로 돌기 (E)"),
                                ("←", LEFT, "왼쪽으로 (A)"), ("↓", BACK, "뒤로 (S)"), ("→", RIGHT, "오른쪽으로 (D)")):
            key = "QWEASD"[len(ways)]
            button = QPushButton(f"{sign}   {key}", objectName="way", toolTip=tr(hint), accessibleName=tr(hint))
            self.view.ways[way] = button
            button.pressed.connect(lambda way=way: (self.view.held.append(way), self.view.steer()))
            button.released.connect(lambda way=way: way in self.view.held and self.view.held.remove(way))
            ways.append(button)
        section(tr("걷기"), ways, 3)
        layout.addWidget(QLabel(tr("누르고 있는 동안 걷습니다. Shift를 함께 누르면 빨라집니다."), objectName="small", wordWrap=True))
        gestures = []
        for i, (name, (title, _)) in enumerate(GESTURES.items(), 1):
            button = QPushButton(tr(title), objectName="gesture", clicked=lambda _, name=name: self.gesture(name))
            button.setIcon(pose_icon(i))
            button.setIconSize(QSize(23, 23))
            key = QLabel(str(i), button, objectName="key", alignment=Qt.AlignmentFlag.AlignCenter)
            badge = QHBoxLayout(button)
            badge.setContentsMargins(0, 0, 9, 0)
            key.setFixedSize(21, 21)
            badge.addWidget(key, 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            key.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            gestures.append(button)
        section(tr("제스처"), gestures, 2)
        section(tr("실험"), [QPushButton(tr("살짝 밀기"), clicked=lambda: self.push(110)),
                           QPushButton(tr("세게 밀기"), clicked=lambda: self.push(260))], 2)
        layout.addStretch()
        layout.addWidget(QLabel(tr("로봇은 스스로 균형을 잡습니다. 넘어지면 R을 눌러 다시 세우세요.\n직접 움직여 봤다면 '코드' 탭에서 첫 스크립트를 실행해 보세요."),
                                objectName="tip", wordWrap=True))
        return page

    def gesture(self, name):
        if self.brain.mode == STANDS:
            self.brain.start_gesture(name)

    def push(self, newtons):
        angle = np.random.uniform(0, 2 * np.pi)
        self.brain.push(np.cos(angle), np.sin(angle), newtons)

    def hold(self, on):
        self.brain.paused = on
        self.pause.setText(tr("재생  (Space)" if on else "일시 정지  (Space)"))
        if self.tabs.currentIndex() != 1 or self.side.isHidden():
            self.view.setFocus()

    def closeEvent(self, event):
        self.scripts.end()


def icon():
    picture = QPixmap(QSize(64, 64))
    picture.fill(Qt.GlobalColor.transparent)
    painter = QPainter(picture)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    for colour, box, round in (("#4954d9", (2, 2, 60, 60), 16), ("#ffffff", (15, 12, 34, 40), 15), ("#1a1f29", (20, 21, 24, 13), 6)):
        painter.setBrush(QColor(colour))
        painter.drawRoundedRect(*box, round, round)
    painter.end()
    return QIcon(picture)


def main():
    sys.setswitchinterval(.001)             # the robot should not wait for the window
    choice = Choice()
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.styleHints().setColorScheme(Qt.ColorScheme.Light)
    app.setWindowIcon(icon())
    hub = Hub()
    brain = Brain(hub)
    window = Window(brain, choice)
    # There is no console that could show these.
    mujoco.set_mju_user_warning(brain.note)
    threading.excepthook = lambda problem: brain.note(tr("문제가 생겼어요: {}", repr(problem.exc_value)))
    sys.excepthook = lambda *problem: window.scripts.tell("".join(traceback.format_exception(*problem)))
    hub.start()
    brain.start()
    window.show()
    code = app.exec()
    brain.closing = True
    brain.join(1)
    hub.close()
    return code
