"""Level 3D scanner at the head camera. World-space returns are in metres."""
import math
import mujoco
import numpy as np
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPen
from PySide6.QtWidgets import QWidget
from robots.eyes import ONLY, FAR
from robots import motion

AZ, EL = np.meshgrid(np.radians(np.arange(360)), np.radians(np.linspace(-60, 25, 32)))
RAYS = np.stack([np.cos(AZ)*np.cos(EL), np.sin(AZ)*np.cos(EL), np.sin(EL)], -1).reshape(-1,3)
DOWN = RAYS[:,2] < 0
PALETTE = np.array([[64,111,191],[45,205,243],[78,246,191],[255,213,102],[255,111,142]])
COLORS = np.column_stack([np.interp(np.linspace(0,4,256), np.arange(5), c) for c in PALETTE.T]).astype(np.uint8)


class Cloud:
    def __init__(self):
        self.ids = np.empty(len(RAYS),np.int32)
        self.dist = np.empty(len(RAYS))
        self.model = None
        self.clear()

    def clear(self):
        self.static = self.points = np.empty((0,3),np.float32)
        self.sensor = np.zeros(3)
        self.last = None
        self.latest = 0

    def snapshot(self, robot, camera):
        if self.model is not robot.model:
            self.model = robot.model
            self.data = mujoco.MjData(self.model)
        mujoco.mj_copyData(self.data, self.model, robot.data)
        self.sensor = self.data.cam_xpos[camera].copy()

    def collect(self):
        # The floor shares a hidden group with the robot. Intersect z=0 separately.
        mujoco.mj_multiRay(self.model,self.data,self.sensor,RAYS.ravel(),ONLY,True,-1,
                           self.ids,self.dist,None,len(RAYS),FAR)
        floor = np.full(len(RAYS),np.inf)
        if self.sensor[2] > 0:
            floor[DOWN] = -self.sensor[2]/RAYS[DOWN,2]
        ground = (self.dist < 0) | (floor < self.dist)
        self.dist[ground] = floor[ground]
        hit = (self.dist > .01) & (self.dist <= FAR)
        xyz = (self.sensor + RAYS[hit]*self.dist[hit,None]).astype(np.float32)
        self.latest = len(xyz)
        static = ground[hit] | (self.model.geom_bodyid[self.ids[hit]] == 0)
        # Keep one sample per 6 cm voxel. Moving objects only contribute current returns.
        if self.last is None or np.linalg.norm(self.sensor-self.last) >= .10:
            combined = np.concatenate((self.static,xyz[static]))
            indices = np.floor(combined/.06).astype(np.int64)
            keys = (indices[:,0]*1048576 + indices[:,1])*1048576 + indices[:,2]
            _, reverse = np.unique(keys[::-1],return_index=True)
            self.static = combined[np.sort(len(keys)-1-reverse)[-60000:]]
            self.last = self.sensor.copy()
        self.points = np.concatenate((self.static,xyz[~static]))

    def export(self, path):
        header = ("ply\nformat binary_little_endian 1.0\ncomment world coordinates in metres\n"
                  f"element vertex {len(self.points)}\nproperty float x\nproperty float y\nproperty float z\nend_header\n")
        with open(path,"wb") as out:
            out.write(header.encode("ascii"))
            out.write(self.points.astype("<f4",copy=False).tobytes())


class Orbit(QWidget):
    def __init__(self, survey):
        super().__init__()
        self.survey = survey
        self.setMinimumHeight(280)
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.drag = None
        self.scale_motion = motion.tween(self,170,self.adjust_scale)
        self.reset()

    def reset(self):
        self.scale_motion.stop()
        self.azimuth, self.pitch, self.span = 32., 32., 10.5
        self.goal = self.span
        self.update()

    def mousePressEvent(self,event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag = event.position()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)

    def mouseReleaseEvent(self,event):
        self.drag = None
        self.setCursor(Qt.CursorShape.OpenHandCursor)

    def mouseDoubleClickEvent(self,event):
        self.reset()

    def mouseMoveEvent(self,event):
        if self.drag is not None:
            delta = event.position()-self.drag
            self.drag = event.position()
            self.azimuth = (self.azimuth + delta.x()*.5)%360
            self.pitch = max(-10,min(89,self.pitch+delta.y()*.4))
            self.update()

    def wheelEvent(self,event):
        self.zoom(.85**(event.angleDelta().y()/120))
        event.accept()

    def zoom(self,factor):
        self.goal = min(35,max(2,self.goal*factor))
        motion.play(self.scale_motion,self.span,self.goal)

    def adjust_scale(self,span):
        self.span = span
        self.update()

    def paintEvent(self,event):
        w,h = self.width(),self.height()
        s = self.survey
        a,b = math.radians(self.azimuth),math.radians(self.pitch)
        ca,sa,cb,sb = math.cos(a),math.sin(a),math.cos(b),math.sin(b)
        basis = np.array([[sa,-ca,0],[-ca*sb,-sa*sb,-cb],[-ca*cb,-sa*cb,sb]],np.float32)
        centre = np.array([*s.position,.65],np.float32)
        scale = min(w,h)/self.span
        def project(point):
            x,y,_ = basis @ (point-centre)
            return QPointF(w*.5+x*scale,h*.5+y*scale)
        image = QImage(w,h,QImage.Format.Format_RGB32)
        image.fill(QColor("#09162a"))
        p = QPainter(image)
        p.setPen(QPen(QColor("#1b3149"),1))
        x,y = np.floor(s.position)
        for i in range(-10,11):
            p.drawLine(project((x+i,y-10,0)),project((x+i,y+10,0)))
            p.drawLine(project((x-10,y+i,0)),project((x+10,y+i,0)))
        p.end()
        points = s.cloud.points
        if len(points):
            xx,yy,depth = ((points-centre) @ basis.T).T
            u,v = (xx*scale+w*.5).astype(int),(yy*scale+h*.5).astype(int)
            visible = (u>=0)&(u<w-1)&(v>=0)&(v<h-1)
            # Depth buffer for overlapping surfaces, including when looking from behind.
            offsets = v[visible]*w+u[visible]
            pixels = np.frombuffer(image.bits(),dtype=np.uint32,count=w*h)
            z = np.full(w*h,-np.inf,np.float32)
            d = depth[visible]
            rgb = COLORS[np.clip(points[visible,2]*100,0,255).astype(int)].astype(np.uint32)
            packed = 0xff000000 | (rgb[:,0]<<16) | (rgb[:,1]<<8) | rgb[:,2]
            for delta in (0,1,w,w+1):
                ix = offsets+delta
                np.maximum.at(z,ix,d)
                front = d >= z[ix]
                pixels[ix[front]] = packed[front]
        p = QPainter(self)
        p.drawImage(0,0,image)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor("#ffbf61"),2))
        previous = None
        for xy in s.trail:
            current = project((*xy,.03)) if xy is not None else None
            if previous is not None and current is not None:
                p.drawLine(previous,current)
            previous = current
        if s.scans:
            sensor = project(s.cloud.sensor)
            p.setPen(QPen(QColor("#fff0bc"),2))
            p.drawLine(project((*s.position,0)),sensor)
            p.setBrush(QColor("#ff954f"))
            p.drawEllipse(sensor,4,4)
            p.drawLine(sensor,project(s.cloud.sensor+np.array([math.cos(s.yaw),math.sin(s.yaw),0])*.55))
        p.setPen(QColor("#c2d7f1"))
        p.drawText(13,23,"XYZ    /    360°    ×    32")
        p.drawText(13,h-13,f"{self.azimuth:.0f}°   /   {self.pitch:.0f}°")
        p.end()
