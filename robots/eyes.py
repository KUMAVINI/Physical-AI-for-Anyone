"""What the robot notices: a camera in its head and a laser that turns around it, as on the real G1.

The names and places of things come straight from the simulation. On a real robot an AI has to find them in the picture.
"""
import mujoco
import numpy as np
from robots.looks import SOLID

WIDE, HIGH = 320, 240           # the picture of the camera
SLOPE = np.tan(np.radians(35))      # half of the angle that it sees from top to bottom
RAYS = np.radians(np.linspace(90, -90, 13))     # directions of the laser from left to right
FAR = 5.                        # metres that it reaches
ONLY = (np.arange(mujoco.mjNGROUP) == SOLID).astype(np.uint8)
CORNERS = np.stack(np.meshgrid(*[(-1, 1)] * 3), -1).reshape(-1, 3)


class Eyes:
    def __init__(self, robot):
        self.robot = robot
        self.camera = robot.model.camera("eyes").id
        self.names = tuple(robot.map.things)
        halves = np.array([robot.map.things[name][0] for name in self.names]).reshape(-1, 3)
        self.bounds = halves[:, None, :] * CORNERS
        self.radius = np.linalg.norm(halves, axis=1)
        self.hit = np.zeros(1, np.int32)

    def ray(self, start, way):
        """How far it is to the next solid thing. -1 if there is none."""
        return mujoco.mj_ray(self.robot.model, self.robot.data, start, way, ONLY, 1, -1, self.hit)

    def ranges(self, angles=RAYS):
        """Metres to the next thing in these directions, counted from straight ahead to the left."""
        robot, yaw = self.robot, self.robot.angles[2]
        start = np.array([*robot.data.qpos[:2], .2])
        directions = yaw + np.atleast_1d(angles)
        vectors = np.zeros((len(directions), 3))
        np.cos(directions, out=vectors[:, 0])
        np.sin(directions, out=vectors[:, 1])
        return np.array([FAR if (d := self.ray(start, way)) < 0 else min(d, FAR) for way in vectors])

    def seen_from(self, points):
        """Places in the picture, from -1 to 1 to the right and upwards, and how deep they lie in it."""
        data = self.robot.data
        way = (points - data.cam_xpos[self.camera]) @ data.cam_xmat[self.camera].reshape(3, 3)
        depth = -way[:, 2]
        safe = np.maximum(depth, .05) * SLOPE
        return np.stack([way[:, 0] / safe / (WIDE / HIGH), way[:, 1] / safe], 1), depth

    def see(self):
        """Everything that is in the picture and not hidden: name, metres, degrees to the left, and its frame there."""
        robot, found = self.robot, []
        eye, yaw = robot.data.cam_xpos[self.camera].copy(), robot.angles[2]
        if not self.names:
            return []
        # Project every centre and its eight corners in one camera transform.
        centres = np.array([robot.map.where(robot, name) for name in self.names])
        points = np.empty((len(centres), 9, 3))
        points[:, 0] = centres
        np.add(centres[:, None, :], self.bounds, out=points[:, 1:])
        spots, depth = self.seen_from(points.reshape(-1, 3))
        frames = spots.reshape(-1, 9, 2)
        visible = (depth[::9] >= .1) & (np.abs(frames[:, 0]).max(axis=1) <= 1)
        for index in np.flatnonzero(visible):
            name, place, spots = self.names[index], centres[index], frames[index]
            way = place - eye
            reach = np.linalg.norm(way)
            free = self.ray(eye, way / reach)
            if 0 < free < reach - self.radius[index] - .05:
                continue
            x, y = place[:2] - robot.data.qpos[:2]
            angle = (np.degrees(np.arctan2(y, x) - yaw) + 180) % 360 - 180
            frame = np.concatenate([spots.min(0), spots.max(0)]).clip(-1, 1)
            found.append({"name": name, "distance": round(float(np.hypot(x, y)), 2), "angle": round(float(angle), 1),
                          "frame": frame.round(3).tolist()})
        return sorted(found, key=lambda thing: thing["distance"])
