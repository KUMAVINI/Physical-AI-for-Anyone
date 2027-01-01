"""The AI tab: what the head camera sees, what the robot makes of it, and teaching it by example."""
import threading
from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPen
from PySide6.QtWidgets import QHBoxLayout, QLabel, QMessageBox, QProgressBar, QPushButton, QSizePolicy, QVBoxLayout, QWidget
from robots import language
from robots.eyes import HIGH, WIDE
from robots.language import tr

PICTURE = "rt/simulator/picture"        # for scripts, half as wide and high: a message cannot be longer
WAYS = (("앞 {:.1f} m/s", "뒤 {:.1f} m/s"), ("왼쪽 {:.1f} m/s", "오른쪽 {:.1f} m/s"), ("왼쪽 회전 {:.0f}°/s", "오른쪽 회전 {:.0f}°/s"))


class Sight(QWidget):
    """The picture of the camera in the head, with a frame around everything that was recognised."""
    def __init__(self):
        super().__init__()
        self.picture, self.things = None, []
        policy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)

    def heightForWidth(self, width):
        return round(width * HIGH / WIDE)

    def paintEvent(self, event):
        if self.picture is None:
            return
        painter, wide, high = QPainter(self), self.width(), self.height()
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        painter.drawImage(self.rect(), self.picture)
        painter.setFont(QFont(language.font(), 9))
        for thing in reversed(self.things):         # the next one on top
            left, low, right, top = thing["frame"]
            frame = QRectF((1 + left) / 2 * wide, (1 - top) / 2 * high, (right - left) / 2 * wide, (top - low) / 2 * high)
            painter.setPen(QPen(QColor("#ffd166"), 2))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(frame)
            text = f"{tr(thing['name'])} {thing['distance']:.1f} m"
            size = painter.fontMetrics().horizontalAdvance(text) + 10
            label = QRectF(min(max(0, frame.x()), wide - size), max(0, frame.y() - 20), size, 19)
            painter.fillRect(label, QColor(16, 20, 28, 210))
            painter.setPen(QColor("#ffd166"))
            painter.drawText(label, Qt.AlignmentFlag.AlignCenter, text)
        painter.end()


class Lab(QWidget):
    def __init__(self, view):
        super().__init__(objectName="page")
        self.view, self.brain, self.busy = view, view.brain, False      # busy: while the networks learn
        self.sight = Sight()
        self.seen, self.does, self.lessons, self.result = (QLabel(wordWrap=True) for _ in range(4))
        self.show_it = QPushButton(tr("1  데모 녹화"), checkable=True, clicked=lambda on: self.teach("show" if on else ""))
        self.learn = QPushButton(tr("2  AI 학습"), clicked=self.train)
        self.alone = QPushButton(tr("3  AI 자동 실행"), checkable=True, clicked=lambda on: self.teach("try" if on else ""))
        self.forget = QPushButton(tr("데모 삭제"), clicked=self.clear)
        self.show_it.setObjectName("record")
        self.forget.setObjectName("danger")
        self.does.setObjectName("readout")
        layout, row, last = QVBoxLayout(self, spacing=7), QHBoxLayout(), QHBoxLayout()
        layout.setContentsMargins(16, 12, 16, 14)
        layout.addWidget(QLabel(tr("모방 학습"), objectName="head"))
        for button in (self.show_it, self.learn, self.alone):
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)       # the keys stay with the robot
            row.addWidget(button, 1)
        self.forget.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        layout.addLayout(row)
        last.addWidget(self.lessons, 1)
        last.addWidget(self.forget)
        layout.addLayout(last)
        self.progress = QProgressBar(minimum=0, maximum=100, textVisible=False)
        self.progress.setFixedHeight(6)
        self.progress.hide()
        layout.addWidget(self.progress)
        layout.addWidget(self.result)
        layout.addWidget(QLabel(tr("헤드 카메라"), objectName="head"))
        layout.addWidget(self.sight)
        layout.addWidget(self.seen)
        layout.addWidget(self.does)
        layout.addWidget(QLabel(tr("키보드로 미션을 세 번쯤 직접 해 보세요. AI가 그 데모로 학습해서 처음 보는 위치에서도 혼자 해냅니다."),
                                objectName="small", wordWrap=True))
        layout.addStretch()
        layout.addWidget(QLabel(tr("피지컬 AI는 인식, 판단, 행동을 반복합니다. 여기서는 신경망이 1초에 10번, 센서 값 21개(물건의 방향과 거리, "
                                   "라이다)를 속도 3개(앞뒤, 좌우, 회전)로 바꿉니다. 물건의 이름과 위치는 시뮬레이터가 알려 주는 값입니다."),
                                objectName="small", wordWrap=True))
        QTimer(self, interval=100, timeout=self.look).start()

    def look(self):
        """10 times a second, as long as somebody looks at it or a script asks for the picture."""
        brain = self.brain
        asked = brain.hub.routes.get(PICTURE)
        if not (self.isVisible() or asked):
            return
        pixels = self.view.shoot(WIDE, HIGH, head=True)
        if asked:
            brain.hub.send(PICTURE, pixels[::2, ::2].tobytes())
        if not self.isVisible():
            return
        with brain.lock:
            things = brain.eyes.see()
        self.sight.picture = QImage(pixels.data, WIDE, HIGH, 3 * WIDE, QImage.Format.Format_RGB888).copy()
        self.sight.things = things
        self.sight.update()
        self.seen.setText(tr("인식: {}", ", ".join(
            tr("{} 왼쪽 {:.0f}°" if thing["angle"] > 0 else "{} 오른쪽 {:.0f}°", tr(thing["name"]), abs(thing["angle"]))
            for thing in things) or tr("아는 물건이 안 보여요")))
        self.does.setText(tr("행동: {}", ", ".join(
            tr(way[speed < 0], abs(speed) * unit) for speed, way, unit in zip(brain.goal.tolist(), WAYS, (1, 1, 57.3))
            if abs(speed) > .04) or tr("정지")))
        self.tell()

    def tell(self):
        """The state of the lessons."""
        brain, learner = self.brain, self.brain.learner
        task, count = bool(brain.robot.map.task), len(learner.lessons)
        self.show_it.setEnabled(task and not self.busy)
        self.learn.setEnabled(task and count > 0 and not self.busy)
        self.alone.setEnabled(task and learner.layers is not None and not self.busy)
        self.forget.setVisible(count > 0 and not self.busy)
        self.show_it.setChecked(brain.study == "show")
        self.alone.setChecked(brain.study == "try")
        self.lessons.setText(tr("위에서 맵을 고르면 미션이 나옵니다.") if not task else
                             tr("데모 {}개, {:.0f}초", count, learner.seconds) if count else
                             tr("성공할 때마다 데모가 하나씩 저장됩니다.") if brain.study == "show" else tr("아직 데모가 없어요."))
        part, first, now = learner.progress
        self.progress.setVisible(self.busy)
        if self.busy:
            self.progress.setValue(round(100 * part))
            self.result.setText(tr("학습 중 {:.0%}: 데모와의 오차 {:.2f} → {:.2f}", part, first, now))
        elif brain.study == "try":
            self.result.setText(tr("AI 자동 실행: {}번 중 {}번 성공", brain.tries, brain.right) if brain.tries else tr("AI 자동 실행 중"))
        elif learner.layers is not None:
            self.result.setText(tr("학습 완료 (오차 {:.2f} → {:.2f}). 3번을 눌러 보세요. 잘 못하면 데모를 더 녹화하고 다시 학습하면 됩니다.", first, now))
        else:
            self.result.setText("")

        self.result.setVisible(bool(self.result.text()))

    def teach(self, how):
        self.brain.teach(how)
        self.view.setFocus()

    def train(self):
        self.brain.teach()
        self.busy, learner = True, self.brain.learner

        def work():
            try:
                learner.train()
            finally:
                self.busy = False
        threading.Thread(target=work, daemon=True, name="learning").start()

    def clear(self):
        ask = QMessageBox(QMessageBox.Icon.Question, tr("데모 삭제"), tr("{}에서 녹화한 데모를 모두 삭제할까요?", tr(self.brain.robot.map.title)),
                          parent=self)
        yes = ask.addButton(tr("삭제"), QMessageBox.ButtonRole.AcceptRole)
        ask.addButton(tr("취소"), QMessageBox.ButtonRole.RejectRole)
        ask.exec()
        if ask.clickedButton() == yes:
            self.brain.teach()
            self.brain.learner.forget()
