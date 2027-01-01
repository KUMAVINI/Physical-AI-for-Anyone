"""Planar occupancy mapping using simulated ground-truth pose. Image up is +X."""
from collections import deque
import math
import mujoco
import numpy as np
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QColor, QImage, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFileDialog
from robots.eyes import FAR, ONLY
from robots.language import tr
from robots import HOME, motion
from robots.cloud import Cloud, Orbit

CELL, SIZE, N = .1, 400, 720
ANGLES = np.arange(N) * (2 * np.pi / N)
BEAMS = np.column_stack((np.cos(ANGLES), np.sin(ANGLES), np.zeros(N)))
STEPS = np.arange(0, FAR, CELL / 2)
OFFSETS = BEAMS[:, None, :2] * STEPS[None, :, None]
UNKNOWN, FREE, HIT = 0, 1, 2


class Survey:
    def __init__(self):
        self.ids = np.empty(N, np.int32)
        self.distances = np.empty(N)
        self.grid = np.zeros((SIZE, SIZE), np.uint8)
        self.trail = deque(maxlen=4000)
        self.cloud = Cloud()
        self.is3d = True
        self.active = False
        self.clear()

    def clear(self):
        self.cloud.clear()
        self.origin = np.zeros(2)
        self.position = np.zeros(2)
        self.yaw = 0.
        self.grid.fill(UNKNOWN)
        self.trail.clear()
        self.epoch = None
        self.scans = 0

    def scan(self, brain):
        with brain.lock:
            if self.epoch != brain.scene_id:
                self.clear()
                self.epoch = brain.scene_id
            robot = brain.robot
            start = np.array([*robot.data.qpos[:2], .2])
            yaw = float(robot.angles[2])
            self.cloud.snapshot(robot,brain.eyes.camera)
            # Full turns are invariant to heading. Sample directly in the world frame.
            mujoco.mj_multiRay(robot.model, robot.data, start, BEAMS.ravel(), ONLY, True,
                               -1, self.ids, self.distances, None, N, FAR)
        self.cloud.collect()
        self.integrate(start[:2], yaw, self.distances)

    def integrate(self, position, yaw, distances):
        self.position, self.yaw = np.array(position), yaw
        local = self.position - self.origin
        if np.max(np.abs(local)) >= SIZE * CELL / 2 - FAR - CELL:
            shift = np.rint(local / CELL).astype(int)
            self.origin += shift * CELL
            self.grid = np.roll(self.grid, shift, axis=(0, 1))
            for axis, amount in enumerate(shift):
                if amount:
                    edge = self.grid if axis == 0 else self.grid.T
                    if amount > 0:
                        edge[:amount] = UNKNOWN
                    else:
                        edge[amount:] = UNKNOWN
        hit = (distances >= 0) & (distances < FAR)
        depth = np.where(hit, distances, FAR)
        centre = SIZE / 2 - (self.position - self.origin) / CELL
        empty = STEPS < depth[:, None]
        row, col = (centre - OFFSETS[empty] / CELL).astype(np.int32).T
        self.grid[row, col] = FREE
        row, col = (centre - BEAMS[hit, :2] * depth[hit, None] / CELL).astype(np.int32).T
        self.grid[row, col] = HIT
        if not self.trail or self.trail[-1] is None or np.linalg.norm(self.position - self.trail[-1]) >= CELL:
            self.trail.append(self.position.copy())
        self.scans += 1


class Plot(QWidget):
    def __init__(self, survey):
        super().__init__()
        self.survey, self.span = survey, 12
        self.setMinimumHeight(280)

    def paintEvent(self, event):
        painter = QPainter(self)
        self.draw(painter, self.width(), self.height())
        painter.end()

    def export(self, path):
        # Include every observed cell, independent of the preview zoom.
        s = self.survey
        observed = np.argwhere(s.grid != UNKNOWN)
        centre, span = s.position, 12
        if len(observed):
            low, high = observed.min(axis=0), observed.max(axis=0)
            centre = s.origin + (SIZE/2 - (low+high+1)/2) * CELL
            span = max(12, math.ceil(max(high-low+1)*CELL + 2))
        image = QImage(1200,1200,QImage.Format.Format_RGB32)
        painter = QPainter(image)
        try:
            painter.setFont(self.font())
            self.draw(painter,1200,1200,centre,span)
        finally:
            painter.end()
        return image.save(path, "PNG")

    def draw(self, p, w, h, centre=None, span=None):
        s = self.survey
        if centre is None:
            centre = s.position
        unit = min(w, h) / (span or self.span)
        cx, cy = w/2, h/2
        p.fillRect(0, 0, w, h, QColor("#101f33"))
        pic = QImage(s.grid.data, SIZE, SIZE, SIZE, QImage.Format.Format_Indexed8)
        pic.setColorTable([QColor(c).rgb() for c in ("#101f33", "#30546a", "#74edd1")])
        def project(xy):
            x,y = (centre - xy) * unit
            return QPointF(cx+y, cy+x)
        origin = project(s.origin)
        width = SIZE*CELL*unit
        p.drawImage(QRectF(origin.x()-width/2, origin.y()-width/2, width, width), pic)
        p.setPen(QPen(QColor(206,235,255,30), 1))
        for dx in np.arange(origin.x() % unit, w, unit):
            p.drawLine(QPointF(dx,0), QPointF(dx,h))
        for dy in np.arange(origin.y() % unit, h, unit):
            p.drawLine(QPointF(0,dy), QPointF(w,dy))
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor("#ffbf61"), 2))
        if len(s.trail)>1:
            run = []
            for point in s.trail:
                if point is None:
                    if len(run)>1:
                        p.drawPolyline(QPolygonF(run))
                    run = []
                else:
                    run.append(project(point))
            if len(run)>1:
                p.drawPolyline(QPolygonF(run))
        p.setPen(QPen(QColor(190,223,250,110), 1, Qt.PenStyle.DashLine))
        robot = project(s.position)
        p.drawEllipse(robot, FAR*unit,FAR*unit)
        p.setPen(QPen(QColor("#e5efff"), 2))
        p.drawText(13,22,"↑  +X")
        p.drawLine(QPointF(14,h-15),QPointF(14+unit,h-15))
        p.drawText(14,h-22,"1 m")
        p.save()
        p.translate(robot)
        p.rotate(-math.degrees(s.yaw))
        p.setBrush(QColor("#5570ff"))
        p.drawPolygon(QPolygonF([QPointF(0,-13),QPointF(9,9),QPointF(0,5),QPointF(-9,9)]))
        p.restore()


class Mapping(QWidget):
    def __init__(self, view, survey):
        super().__init__(objectName="page")
        self.view, self.survey = view, survey
        layout = QVBoxLayout(self, spacing=10)
        layout.setContentsMargins(18,16,18,16)
        heading = QHBoxLayout()
        heading.addWidget(QLabel(tr("라이다 지도"), objectName="head"))
        heading.addStretch()
        self.mode = []
        for dimension in ("2D","3D"):
            button = QPushButton(dimension,checkable=True,clicked=lambda _, d=dimension:self.select(d=="3D"))
            button.setFixedWidth(45)
            heading.addWidget(button)
            self.mode.append(button)
        for label, delta in (("−", 4), ("+", -4)):
            button = QPushButton(label, clicked=lambda _, n=delta: self.orbit.zoom(1.22 if n>0 else .82) if survey.is3d else self.zoom(n))
            button.setAccessibleName(tr("축소" if delta > 0 else "확대"))
            button.setFixedWidth(36)
            heading.addWidget(button)
        layout.addLayout(heading)
        self.plot = Plot(survey)
        self.orbit = Orbit(survey)
        layout.addWidget(self.plot,1)
        layout.addWidget(self.orbit,1)
        self.gradient = QLabel(tr("높이    0 m                  1 m                  2.5 m +"))
        self.gradient.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.gradient.setStyleSheet("color:#081d34; font-weight:700; border-radius:5px; padding:4px;"
            "background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #599ce8,stop:.25 #2dcdf3,stop:.5 #4ef6bf,stop:.75 #ffd566,stop:1 #ff839a)")
        layout.addWidget(self.gradient)
        self.key = QWidget()
        legend = QHBoxLayout()
        for colour, title in (("#17af95", tr("장애물")), ("#30546a",tr("빈 공간")), ("#ee9926",tr("이동 경로"))):
            dot = QLabel()
            dot.setFixedSize(10,10)
            dot.setStyleSheet(f"background:{colour}; border-radius:5px")
            legend.addWidget(dot)
            legend.addWidget(QLabel(title,objectName="small"))
            legend.addStretch()
        self.key.setLayout(legend)
        legend.setContentsMargins(0,0,0,0)
        layout.addWidget(self.key)
        self.status = QLabel(objectName="readout",wordWrap=True)
        layout.addWidget(self.status)
        buttons = QHBoxLayout()
        self.toggle = QPushButton(objectName="main", clicked=self.switch)
        self.export = QPushButton(clicked=self.save)
        for button in (self.toggle, QPushButton(tr("지도 지우기"),clicked=self.erase), self.export):
            buttons.addWidget(button,1)
        layout.addLayout(buttons)
        self.help3d = QLabel(tr("드래그로 회전 · 휠로 확대 · 두 번 클릭해 시점 초기화. 맵을 바꾸거나 리셋하면 기록이 지워집니다."), objectName="small", wordWrap=True)
        layout.addWidget(self.help3d)
        self.help2d = QLabel(tr("WASD로 이동하며 주변을 탐색하세요. 어두운 곳은 미탐색 영역입니다. 맵을 바꾸거나 리셋하면 지도가 지워집니다."),objectName="small",wordWrap=True)
        layout.addWidget(self.help2d)
        for button in self.findChildren(QPushButton):
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.displayed = self.target = 0
        self.counter = motion.tween(self,125,self.show_count)
        self.select(survey.is3d)

    def select(self, spatial):
        if spatial != self.survey.is3d:
            motion.transition(self,0)
        self.survey.is3d = spatial
        self.mode[0].setChecked(not spatial)
        self.mode[1].setChecked(spatial)
        for widget in (self.orbit,self.gradient,self.help3d):
            widget.setVisible(spatial)
        for widget in (self.plot,self.key,self.help2d):
            widget.setVisible(not spatial)
        self.export.setText(tr("PLY 저장" if spatial else "PNG 저장"))
        self.counter.stop()
        self.target = self.displayed = 0
        self.refresh()
        self.view.setFocus()

    def show_count(self,value):
        self.displayed = value
        if self.survey.is3d:
            self.status.setText(tr("포인트 {:,}개   ·   반경 5 m   ·   {}회 스캔", round(value),self.survey.scans))
        else:
            self.status.setText(tr("탐색 {:.1f} m²   ·   반경 5 m   ·   {}회 스캔", value,self.survey.scans))

    def zoom(self, delta):
        self.plot.span = min(32, max(8,self.plot.span+delta))
        self.plot.update()

    def switch(self):
        if self.survey.active and self.survey.trail:
            self.survey.trail.append(None)
        self.survey.active = not self.survey.active
        self.refresh()
        self.view.setFocus()

    def erase(self):
        self.survey.active = False
        self.survey.clear()
        self.refresh()
        self.view.setFocus()

    def refresh(self):
        s = self.survey
        self.toggle.setText(tr("스캔 정지" if s.active else "스캔 시작"))
        count = len(s.cloud.points) if s.is3d else np.count_nonzero(s.grid)*CELL**2
        self.export.setEnabled(bool(count))
        if count != self.target and self.isVisible() and count:
            motion.play(self.counter,self.displayed,count)
        elif not self.counter.state() == self.counter.State.Running or not count:
            self.counter.stop()
            self.show_count(count)
        self.target = count
        (self.orbit if s.is3d else self.plot).update()

    def save(self):
        spatial = self.survey.is3d
        ext = "ply" if spatial else "png"
        path, _ = QFileDialog.getSaveFileName(self,self.export.text(),str(HOME/("map."+ext)),f"{ext.upper()} (*.{ext})")
        if path:
            if not path.lower().endswith("."+ext):
                path += "."+ext
            try:
                if spatial:
                    self.survey.cloud.export(path)
                    ok = True
                else:
                    ok = self.plot.export(path)
            except OSError:
                ok = False
            self.view.brain.note(tr("저장 완료 · {}",path) if ok else tr("지도를 저장할 수 없습니다."))
        self.view.setFocus()
