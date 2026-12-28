"""Movements of the arms and the waist, in degrees. The legs keep the balance meanwhile.

A gesture is a list of (seconds, angles): the time to get there from the step before, and the joints that differ from the
usual posture. An elbow is straight at 90 degrees and bent at a right angle at 0.
"""
import numpy as np
from robots.robot import NAMES, STAND

MIRROR = {"shoulder_pitch": 1, "shoulder_roll": -1, "shoulder_yaw": -1, "elbow": 1, "wrist_roll": -1, "wrist_pitch": 1,
          "wrist_yaw": -1}


def left(**angles):
    return {"left_" + joint: angle for joint, angle in angles.items()}


def right(**angles):
    """Given as for the left arm, so that a positive roll always leads away from the body."""
    return {"right_" + joint: angle * MIRROR[joint] for joint, angle in angles.items()}


def both(**angles):
    return left(**angles) | right(**angles)


def again(times, *steps):
    return list(steps) * times


UP = dict(shoulder_roll=72, shoulder_yaw=90, elbow=-5)       # the upper arm to the side, the hand above it
OPEN = dict(shoulder_pitch=-45, shoulder_roll=15, shoulder_yaw=22, elbow=25)
GESTURES = {
    "wave": ("손 흔들기", [(.8, right(**UP)), *again(3, (.28, right(**UP | {"elbow": -30})),
                                                 (.28, right(**UP | {"elbow": 25}))), (.2, right(**UP))]),
    "bow": ("인사하기", [(.9, both(shoulder_roll=8, elbow=85) | {"waist_pitch": 24}), (.7, both(shoulder_roll=8, elbow=85)
                                                                            | {"waist_pitch": 24})]),
    "hands_up": ("만세", [(1.1, both(shoulder_roll=118, elbow=80)), *again(2, (.3, both(shoulder_roll=104, elbow=70)),
                                                                         (.3, both(shoulder_roll=118, elbow=80)))]),
    "clap": ("박수", [(.8, both(**OPEN)), *again(4, (.16, both(**OPEN | {"shoulder_yaw": -24})), (.16, both(**OPEN)))]),
    "shake_hand": ("악수", [(.9, right(shoulder_pitch=-35, shoulder_roll=4, elbow=42)),
                          *again(3, (.28, right(shoulder_pitch=-43, shoulder_roll=4, elbow=34)),
                                 (.28, right(shoulder_pitch=-35, shoulder_roll=4, elbow=42)))]),
    "high_five": ("하이파이브", [(.8, right(shoulder_pitch=-120, shoulder_roll=12, elbow=5)),
                             (.6, right(shoulder_pitch=-120, shoulder_roll=12, elbow=5)),
                             (.18, right(shoulder_pitch=-105, shoulder_roll=8, elbow=35)),
                             (.4, right(shoulder_pitch=-105, shoulder_roll=8, elbow=35))]),
    "hug": ("안아 주기", [(1., both(shoulder_pitch=-50, shoulder_roll=45, elbow=55)),
                       (.8, both(shoulder_pitch=-50, shoulder_roll=8, shoulder_yaw=-26, elbow=25)),
                       (.9, both(shoulder_pitch=-50, shoulder_roll=8, shoulder_yaw=-26, elbow=25))]),
    "cheer": ("파이팅", [(.6, right(shoulder_pitch=-60, shoulder_roll=8, elbow=-50)),
                      *again(2, (.22, right(shoulder_pitch=-125, shoulder_roll=10, elbow=15)),
                             (.26, right(shoulder_pitch=-60, shoulder_roll=8, elbow=-50))),
                      (.22, right(shoulder_pitch=-140, shoulder_roll=10, elbow=35)),
                      (.6, right(shoulder_pitch=-140, shoulder_roll=10, elbow=35))]),
}
# The numbers of the official arm service, and what comes closest to them here
OFFICIAL = {15: "hands_up", 17: "clap", 18: "high_five", 19: "hug", 23: "cheer", 25: "wave", 26: "wave", 27: "shake_hand"}
REST = np.degrees(STAND)


class Gesture:
    def __init__(self, name):
        self.name, (self.title, steps) = name, GESTURES[name]
        self.times, self.poses = [0.], [REST]
        for seconds, angles in steps + [(.9, {})]:
            pose = REST.copy()
            for joint, angle in angles.items():
                pose[NAMES.index(joint)] = angle
            self.times.append(self.times[-1] + seconds)
            self.poses.append(pose)
        self.seconds = self.times[-1]
        moved = np.ptp(self.poses, axis=0) > 0
        self.joints = np.flatnonzero(moved)
        self.still = moved[12:22].any()         # only the right arm can move while the robot walks

    def release(self, time):
        """From wherever the arms are now back to the usual posture."""
        self.poses, self.times = [np.degrees(self.at(time)), REST], [time, time + .8]
        self.seconds = self.times[-1]

    def at(self, time):
        """The angles in radians. Every step starts and ends gently."""
        i = min(np.searchsorted(self.times, time, "right"), len(self.times) - 1)
        part = np.clip((time - self.times[i - 1]) / (self.times[i] - self.times[i - 1]), 0, 1)
        part = part * part * (3 - 2 * part)
        return np.radians(self.poses[i - 1] * (1 - part) + self.poses[i] * part)
