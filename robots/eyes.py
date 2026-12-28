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
ONLY = np.arange(mujoco.mjNGROUP) == SOLID


class Eyes:
    def __init__(self, robot):
        self.robot = robot
        self.camera = robot.model.camera("eyes").id
        self.hit = np.zeros(1, np.int32)

    def ray(self, start, way):
        """How far it is to the next solid thing. -1 if there is none."""
        return mujoco.mj_ray(self.robot.model, self.robot.data, start, way, ONLY.astype(np.uint8), 1, -1, self.hit)

    def ranges(self, angles=RAYS):
        """Metres to the next thing in these directions, counted from straight ahead to the left."""
        robot, yaw = self.robot, self.robot.angles[2]
        start = np.array([*robot.data.qpos[:2], .2])
        found = [self.ray(start, np.array([np.cos(yaw + a), np.sin(yaw + a), 0])) for a in np.atleast_1d(angles)]
        return np.array([FAR if d < 0 else min(d, FAR) for d in found])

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
        for name, (half, _) in robot.map.things.items():
            place = robot.map.where(robot, name)
            corners = place + np.array(half) * np.stack(np.meshgrid(*[(-1, 1)] * 3), -1).reshape(-1, 3)
            spots, depth = self.seen_from(np.vstack([place, corners]))
            if depth[0] < .1 or np.abs(spots[0]).max() > 1:
                continue
            way = place - eye
            reach = np.linalg.norm(way)
            free = self.ray(eye, way / reach)
            if 0 < free < reach - np.linalg.norm(half) - .05:
                continue
            x, y = place[:2] - robot.data.qpos[:2]
            angle = (np.degrees(np.arctan2(y, x) - yaw) + 180) % 360 - 180
            frame = np.concatenate([spots.min(0), spots.max(0)]).clip(-1, 1)
            found.append({"name": name, "distance": round(float(np.hypot(x, y)), 2), "angle": round(float(angle), 1),
                          "frame": frame.round(3).tolist()})
        return sorted(found, key=lambda thing: thing["distance"])
