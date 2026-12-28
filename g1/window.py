"""The window: the robot in its room on the left, buttons and scripts on the right."""
import os
import re
import sys
import threading
import time
import traceback
from pathlib import Path
import mujoco
import numpy as np
from PySide6.QtCore import QFileSystemWatcher, QPointF, QProcess, QProcessEnvironment, QRect, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import (QColor, QFont, QIcon, QImage, QKeySequence, QPainter, QPainterPath, QPen, QPixmap, QShortcut,
                           QSyntaxHighlighter, QTextCharFormat, QTextCursor, QTextFormat)
from PySide6.QtWidgets import (QApplication, QComboBox, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit,
                               QPushButton, QTabWidget, QTextEdit, QVBoxLayout, QWidget)
from g1 import FILES, HOME
from g1.brain import OFF, SCRIPT, SOFT, STANDS, Brain
from g1.gestures import GESTURES
from g1.link import PORT, Hub

LARGEST = 1920, 1200            # the picture that MuJoCo draws at most, see robot.py
AHEAD, BACK, LEFT, RIGHT, TURN_LEFT, TURN_RIGHT = (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)
# By the number of the key, which stays the same while Korean is switched on
KEYS = {0x57: AHEAD, 0x53: BACK, 0x41: LEFT, 0x44: RIGHT, 0x51: TURN_LEFT, 0x45: TURN_RIGHT, 0x26: AHEAD, 0x28: BACK,
        0x25: TURN_LEFT, 0x27: TURN_RIGHT}
STYLE = """
* { font-family: 'Malgun Gothic', 'Segoe UI'; font-size: 10pt; color: #e9edf5; }
#window, #page { background: #1a1f29; }
QLabel#head { color: #9aa7bd; font-weight: 600; padding-top: 6px; }
QLabel#small { color: #9aa7bd; font-size: 9pt; }
QPushButton { background: #2b3343; border: 1px solid #38425a; border-radius: 8px; padding: 9px 10px; }
QPushButton:hover { background: #364057; }
QPushButton:pressed, QPushButton:checked { background: #2f6fed; border-color: #2f6fed; }
QPushButton:disabled { color: #67738a; background: #222835; }
QPushButton:focus { border-color: #7fb0ff; }
QPushButton#main { background: #2f6fed; border-color: #2f6fed; font-weight: 600; }
QPushButton#main:hover { background: #4681f5; }
QPushButton#stop { background: #b3403c; border-color: #b3403c; font-weight: 600; }
QPushButton#way { font-size: 15pt; padding: 7px; }
QTabWidget::pane { border: 0; }
QTabBar::tab { background: transparent; color: #9aa7bd; padding: 10px 22px; font-weight: 600; border-bottom: 2px solid #2b3343; }
QTabBar::tab:selected { color: #ffffff; border-bottom: 2px solid #5b9dff; }
QComboBox, QLineEdit { background: #12161e; border: 1px solid #38425a; border-radius: 8px; padding: 8px 10px; }
QComboBox::drop-down { border: 0; width: 26px; }
QComboBox QAbstractItemView { background: #222938; border: 1px solid #38425a; selection-background-color: #2f6fed; outline: 0; }
QPlainTextEdit { background: #12161e; border: 1px solid #2b3343; border-radius: 8px; padding: 6px;
                 font-family: 'Cascadia Mono', Consolas, 'Malgun Gothic'; selection-background-color: #34548c; }
QScrollBar { background: transparent; border: 0; }
QScrollBar:vertical { width: 10px; }
QScrollBar:horizontal { height: 10px; }
QScrollBar::handle { background: #3a455c; border-radius: 4px; margin: 1px; }
QScrollBar::handle:vertical { min-height: 30px; }
QScrollBar::handle:horizontal { min-width: 30px; }
QScrollBar::handle:hover { background: #4d5b78; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: none; }
QToolTip { background: #2b3343; border: 1px solid #38425a; padding: 5px; }
"""


class View(QWidget):
    """MuJoCo draws into a picture in memory, so that text and buttons can lie on top of it."""
    def __init__(self, brain):
        super().__init__()
        self.brain, self.model = brain, brain.robot.model
        self.gl = mujoco.GLContext(*LARGEST)
        self.gl.make_current()
        self.scene = mujoco.MjvScene(self.model, maxgeom=1000)
        self.artist = mujoco.MjrContext(self.model, mujoco.mjtFontScale.mjFONTSCALE_100)
        mujoco.mjr_setBuffer(mujoco.mjtFramebuffer.mjFB_OFFSCREEN, self.artist)
        self.option, self.camera = mujoco.MjvOption(), mujoco.MjvCamera()
        self.camera.distance, self.camera.azimuth, self.camera.elevation = 2.9, 204, -10
        self.camera.lookat = 0, 0, .78
        self.pixels, self.held, self.grip, self.ring = None, [], None, (QPointF(), 0.)
        self.toast, self.toasted = "", 0.
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMinimumSize(520, 420)
        self.help = QPushButton(self, objectName="main", clicked=self.rescue)
        self.help.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.help.hide()
        QTimer(self, interval=16, timerType=Qt.TimerType.PreciseTimer, timeout=self.update).start()
        QTimer(self, interval=100, timeout=self.steer).start()

    # Picture

    def paintEvent(self, event):
        ratio = self.devicePixelRatioF()
        ratio *= min(1, LARGEST[0] / (self.width() * ratio), LARGEST[1] / (self.height() * ratio))
        width, height = int(self.width() * ratio), int(self.height() * ratio)
        if self.pixels is None or self.pixels.shape[:2] != (height, width):
            self.pixels = np.empty((height, width, 3), np.uint8)
        brain, data = self.brain, self.brain.robot.data
        with brain.lock:
            self.camera.lookat[:2] += (data.qpos[:2] - self.camera.lookat[:2]) * .12
            mujoco.mjv_updateScene(self.model, data, self.option, None, self.camera, mujoco.mjtCatBit.mjCAT_ALL, self.scene)
            head = data.geom_xpos[brain.robot.head] + (0, 0, .16)
        area = mujoco.MjrRect(0, 0, width, height)
        mujoco.mjr_render(area, self.scene, self.artist)
        mujoco.mjr_readPixels(self.pixels, None, area, self.artist)
        picture = QImage(self.pixels.data, width, height, 3 * width, QImage.Format.Format_RGB888)
        picture = picture.flipped(Qt.Orientation.Vertical)
        picture.setDevicePixelRatio(ratio)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.drawImage(0, 0, picture)
        self.write(painter, head)
        painter.end()

    def write(self, painter, head):
        brain, now = self.brain, time.monotonic()
        colour, state = self.state()
        self.label(painter, state, 16, 16, dot=colour)
        self.label(painter, "외부 통신 없음 · 이 PC 안에서만", self.width() - 16, 16, faint=True, right=True)
        self.label(painter, "WASD 걷기 · QE 돌기 · 끌기 시점 · 휠 확대 · 로봇 클릭 밀기", 16, self.height() - 46, faint=True)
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
            help = "줄을 풀고 바닥에 내려놓기  (G)"
        elif brain.mode in (SOFT, OFF) or brain.robot.fallen:
            help = "일으켜 세우기  (R)"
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
            return "#ffc45c", "일시 정지"
        if brain.mode == SCRIPT:
            return "#5b9dff", "스크립트가 모터를 움직이는 중"
        if brain.mode in (SOFT, OFF):
            return "#ff7a70", "모터 꺼짐" if brain.mode == OFF else "힘을 뺀 상태"
        speed, turn = np.hypot(*brain.mean[:2]), brain.goal[2]
        doing = GESTURES[brain.gesture.name][0] if brain.gesture else "팔은 스크립트가" if brain.arms else ""
        walking = f"걷는 중 {speed:.1f} m/s" if brain.goal[:2].any() else "도는 중" if turn else "" if doing else "서 있음"
        return "#58d68d", " · ".join(filter(None, (walking, doing)))

    def label(self, painter, text, x, y, dot=None, faint=False, right=False, centre=False):
        painter.setFont(QFont("Malgun Gothic", 9 if faint else 11))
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
        painter.setFont(QFont("Malgun Gothic", 12))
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
        eye = self.scene.camera[0]
        ahead, up = np.array(eye.forward), np.array(eye.up)
        way = point - np.array(eye.pos)
        depth = way @ ahead
        if depth < .1:
            return None
        scale = self.height() / 2 / (eye.frustum_top / eye.frustum_near) / depth
        return QPointF(self.width() / 2 + way @ np.cross(ahead, up) * scale, self.height() / 2 - way @ up * scale)

    # Mouse and keys

    def mousePressEvent(self, event):
        self.setFocus()
        place, angle = event.position(), np.radians(self.camera.azimuth)
        found = np.zeros(3), *np.zeros((3, 1), np.int32)
        with self.brain.lock:
            body = mujoco.mjv_select(self.model, self.brain.robot.data, self.option, self.width() / self.height(),
                                     place.x() / self.width(), 1 - place.y() / self.height(), self.scene, *found)
        if body > 0 and event.button() == Qt.MouseButton.LeftButton:
            hard = event.modifiers() & Qt.KeyboardModifier.ShiftModifier
            self.brain.push(np.cos(angle), np.sin(angle), 260 if hard else 130)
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
        self.camera.distance = np.clip(self.camera.distance * .9 ** (event.angleDelta().y() / 120), 1.2, 9)

    def keyPressEvent(self, event):
        key = event.nativeVirtualKey()
        if event.isAutoRepeat():
            return
        if key in KEYS:
            self.held.append(KEYS[key])
            self.steer()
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
        if self.held:
            fast = QApplication.keyboardModifiers() & Qt.KeyboardModifier.ShiftModifier
            speed = np.clip(np.sum(self.held, 0), -1, 1) * ((1, .3, .6) if fast else (.5, .25, .5))
            self.brain.move(*speed, .25)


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
        elif event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            line = self.textCursor().block().text()[:self.textCursor().positionInBlock()]
            space = line[:len(line) - len(line.lstrip())] + "    " * line.split("#")[0].rstrip().endswith(":")
            self.insertPlainText("\n" + space)
            self.ensureCursorVisible()
        else:
            super().keyPressEvent(event)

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
    NEW = '"""내 코드"""\nfrom g1 import G1\n\nrobot = G1()\nrobot.say("안녕!")\nrobot.walk(1)\n'

    def __init__(self, brain):
        super().__init__(objectName="page")
        self.brain, self.path, self.stopped = brain, None, False
        self.choice = QComboBox()
        self.editor, self.out = Editor(), QPlainTextEdit(readOnly=True, maximumBlockCount=2000)
        self.start = QPushButton("▶  실행  (F5)", objectName="main", clicked=self.toggle)
        new = QPushButton("새로 만들기", clicked=self.create)
        self.reset = QPushButton("원래대로", clicked=self.restore, toolTip="고치기 전의 예제로 되돌립니다. Ctrl+Z로 취소할 수 있어요.")
        folder = QPushButton("폴더 열기", clicked=self.show_folder, toolTip="다른 편집기로 고쳐서 저장해도 여기에 바로 나타납니다.")
        self.entry = QLineEdit(placeholderText="스크립트가 물으면 여기에 쓰고 Enter", returnPressed=self.answer)
        self.entry.hide()
        layout, row = QVBoxLayout(self), QHBoxLayout()
        layout.setContentsMargins(16, 14, 16, 16)
        layout.addWidget(self.choice)
        layout.addWidget(self.editor, 5)
        for button, stretch in ((self.start, 3), (self.reset, 2), (new, 2), (folder, 2)):
            row.addWidget(button, stretch)
        layout.addLayout(row)
        layout.addWidget(self.out, 2)
        layout.addWidget(self.entry)
        self.process = QProcess(self, readyReadStandardOutput=self.read, finished=self.finished)
        self.process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.watcher = QFileSystemWatcher(self, fileChanged=self.changed)
        QShortcut(QKeySequence("F5"), self, self.toggle, context=Qt.ShortcutContext.ApplicationShortcut)
        self.fill()
        self.choice.activated.connect(lambda: self.load(Path(self.choice.currentData())))
        self.load(Path(self.choice.itemData(0)))

    def fill(self, selected=None):
        lessons, official = sorted((HOME / "lessons").glob("*.py")), sorted((FILES / "official").glob("*.py"))
        known = {path.name for path in lessons + official}
        self.choice.clear()
        for paths in (lessons, [path for path in sorted(self.MINE.glob("*.py")) if path.name not in known], official):
            if self.choice.count() and paths:
                self.choice.insertSeparator(self.choice.count())
            for path in paths:
                title = re.match(r'"""(.+?)"""', path.read_text(encoding="utf-8", errors="replace"))
                name = f"공식 예제 · {path.stem}" if path in official else f"{title[1]}  ({path.stem})" if title and \
                    path not in lessons else title[1] if title else path.stem
                self.choice.addItem(name, str(path))
        if selected:
            self.choice.setCurrentIndex(self.choice.findData(str(selected)))

    @property
    def file(self):
        """The changed copy, if there is one."""
        own = self.MINE / self.path.name
        return own if own.exists() else self.path

    def load(self, path):
        if self.path:
            self.save()
            self.choice.setCurrentIndex(self.choice.findData(str(path)))
        self.path = path
        self.editor.setPlainText(self.file.read_text(encoding="utf-8", errors="replace"))
        self.watch()

    def watch(self):
        if self.watcher.files():
            self.watcher.removePaths(self.watcher.files())
        self.watcher.addPath(str(self.file))
        self.reset.setEnabled(self.file != self.path)

    def changed(self):
        """Another editor has saved the file. Some replace it, so it has to be watched again."""
        QTimer.singleShot(100, self.reload)

    def reload(self):
        if self.file.exists():
            text = self.file.read_text(encoding="utf-8", errors="replace")
            if text != self.editor.toPlainText():
                self.editor.setPlainText(text)
            self.watch()

    def save(self):
        text, own = self.editor.toPlainText(), self.MINE / self.path.name
        if own != self.path and text == self.path.read_text(encoding="utf-8", errors="replace"):
            own.unlink(missing_ok=True)         # the copy is no longer different
        elif not self.file.exists() or text != self.file.read_text(encoding="utf-8", errors="replace"):
            self.MINE.mkdir(exist_ok=True)
            own.write_text(text, encoding="utf-8")
        self.watch()

    def create(self):
        number = 1
        while (path := self.MINE / f"script{number}.py").exists():
            number += 1
        self.MINE.mkdir(exist_ok=True)
        path.write_text(self.NEW, encoding="utf-8")
        self.save()
        self.fill(path)
        self.load(path)
        self.editor.setFocus()

    def restore(self):
        self.editor.selectAll()
        self.editor.insertPlainText(self.path.read_text(encoding="utf-8"))
        self.save()

    def show_folder(self):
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
        if self.brain.mode != STANDS:
            self.brain.get_up()
        self.window().pause.setChecked(False)
        self.stopped = False
        surroundings = QProcessEnvironment.systemEnvironment()
        for name, value in (("PYTHONUTF8", "1"), ("PYTHONUNBUFFERED", "1"), ("HELLO_G1_PORT", str(PORT)),
                            ("PYTHONDONTWRITEBYTECODE", "1")):
            surroundings.insert(name, value)
        self.process.setProcessEnvironment(surroundings)
        self.process.setWorkingDirectory(str(self.file.parent))
        # The examples of Unitree want the name of a network. It does not matter here.
        self.process.start(str(Path(sys.executable).with_name("python.exe")), [str(self.file), "sim"])
        self.running(True)

    def running(self, on):
        self.start.setText("■  멈추기  (F5)" if on else "▶  실행  (F5)")
        self.start.setObjectName("stop" if on else "main")
        self.start.style().polish(self.start)
        self.entry.setVisible(on)

    def tell(self, text):
        self.out.moveCursor(QTextCursor.MoveOperation.End)
        self.out.insertPlainText(text)
        self.out.ensureCursorVisible()

    def read(self):
        self.tell(bytes(self.process.readAllStandardOutput()).decode("utf-8", "replace").replace("\r\n", "\n"))

    def answer(self):
        self.process.write((self.entry.text() + "\n").encode())
        self.tell(self.entry.text() + "\n")
        self.entry.clear()

    def finished(self, code):
        self.running(False)
        self.brain.calm()
        lines = re.findall(rf'File "{re.escape(str(self.file))}", line (\d+)', self.out.toPlainText())
        if self.stopped:
            self.tell("\n— 멈췄어요 —\n")
        elif code and lines:
            self.tell(f"\n— {lines[-1]}번째 줄에서 오류가 났어요. 바로 위의 마지막 줄이 이유입니다. —\n")
            self.editor.mark(int(lines[-1]))
        else:
            self.tell("\n— 끝 —\n")


class Window(QWidget):
    def __init__(self, brain):
        super().__init__(objectName="window", windowTitle="Hello G1")
        self.brain, self.view, self.scripts = brain, View(brain), Scripts(brain)
        tabs = QTabWidget()
        tabs.addTab(self.controls(), "조종")
        tabs.addTab(self.scripts, "코드")
        tabs.setFixedWidth(470)
        tabs.tabBar().setFocusPolicy(Qt.FocusPolicy.NoFocus)
        tabs.currentChanged.connect(lambda page: (self.scripts.editor if page else self.view).setFocus())
        layout = QHBoxLayout(self, spacing=0)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.view, 1)
        layout.addWidget(tabs)
        self.tabs = tabs
        self.setStyleSheet(STYLE)
        self.resize(1320, 820)
        self.view.setFocus()

    def controls(self):
        page = QWidget(objectName="page")
        layout = QVBoxLayout(page, spacing=8)
        layout.setContentsMargins(16, 14, 16, 16)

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
            button = QPushButton(sign, objectName="way", toolTip=hint, accessibleName=hint)
            button.pressed.connect(lambda way=way: (self.view.held.append(way), self.view.steer()))
            button.released.connect(lambda way=way: way in self.view.held and self.view.held.remove(way))
            ways.append(button)
        section("걷기", ways, 3)
        layout.addWidget(QLabel("누르고 있는 동안 걷습니다. Shift를 함께 누르면 빨라집니다.", objectName="small"))
        section("동작", [QPushButton(f"{i}  {title}", clicked=lambda _, name=name: self.gesture(name))
                       for i, (name, (title, _)) in enumerate(GESTURES.items(), 1)], 2)
        self.pause = QPushButton("일시 정지  (Space)", checkable=True, toggled=self.hold)
        section("실험", [QPushButton("살짝 밀기", clicked=lambda: self.push(110)), QPushButton("세게 밀기", clicked=lambda: self.push(260)),
                       QPushButton("처음 자리로", clicked=self.brain.home), self.pause], 2)
        layout.addStretch()
        layout.addWidget(QLabel("로봇은 스스로 균형을 잡습니다. 넘어지면 R을 눌러 다시 세우세요.\n직접 움직여 봤다면 '코드' 탭에서 첫 스크립트를 실행해 보세요.",
                                objectName="small", wordWrap=True))
        return page

    def gesture(self, name):
        if self.brain.mode == STANDS:
            self.brain.start_gesture(name)

    def push(self, newtons):
        angle = np.random.uniform(0, 2 * np.pi)
        self.brain.push(np.cos(angle), np.sin(angle), newtons)

    def hold(self, on):
        self.brain.paused = on

    def closeEvent(self, event):
        self.scripts.save()
        self.scripts.process.kill()
        self.scripts.process.waitForFinished(1000)


def icon():
    picture = QPixmap(QSize(64, 64))
    picture.fill(Qt.GlobalColor.transparent)
    painter = QPainter(picture)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    for colour, box, round in (("#2f6fed", (2, 2, 60, 60), 16), ("#ffffff", (15, 12, 34, 40), 15), ("#1a1f29", (20, 21, 24, 13), 6)):
        painter.setBrush(QColor(colour))
        painter.drawRoundedRect(*box, round, round)
    painter.end()
    return QIcon(picture)


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.styleHints().setColorScheme(Qt.ColorScheme.Dark)
    app.setWindowIcon(icon())
    hub = Hub()
    brain = Brain(hub)
    window = Window(brain)
    # There is no console that could show these.
    mujoco.set_mju_user_warning(brain.note)
    threading.excepthook = lambda problem: brain.note(f"문제가 생겼어요: {problem.exc_value!r}")
    sys.excepthook = lambda *problem: window.scripts.tell("".join(traceback.format_exception(*problem)))
    hub.start()
    brain.start()
    window.show()
    code = app.exec()
    brain.closing = True
    brain.join(1)
    hub.close()
    return code
