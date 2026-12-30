"""Small neural networks that learn from demonstrations: what the robot noticed, and what the person did then.

People call it imitation learning or behaviour cloning. The training itself is in fast/src/learn.rs.
"""
from contextlib import suppress
import numpy as np
from robots import fast
from robots.eyes import FAR

SCALE = np.array([.5, .25, .5])     # the speeds of the keys: 1 or -1 for the network
RATE = 10                           # times a second


def notice(robot, eyes):
    """What the network gets: two places seen from the robot, the way between them, and how close things are around it.

    Every sideways number changes its sign in a mirror, see mirror().
    """
    yaw = robot.angles[2]
    ahead = np.array([[np.cos(yaw), np.sin(yaw)], [-np.sin(yaw), np.cos(yaw)]])
    first, second = robot.map.focus(robot)
    values = []
    for place in (first, second):
        x, y = ahead @ (place - robot.data.qpos[:2])
        far = 1 + np.hypot(x, y)
        values += [x / far, y / far, 1 / far]
    x, y = ahead @ (second - first)
    values += [x / (.2 + np.hypot(x, y)), y / (.2 + np.hypot(x, y))]
    return np.concatenate([values, np.exp(-eyes.ranges() / (FAR / 4))])


def mirror(seen, done):
    """The same moment in a mirror. That is a second lesson for free."""
    seen, done = seen.copy(), done * (1, -1, -1)
    seen[:, [1, 4, 7]] *= -1
    seen[:, 8:] = seen[:, :7:-1]
    return seen, done


class Learner:
    SIZES, NETS, STEPS = (64, 64), 6, 1500          # neurons, networks side by side, steps of the training

    def __init__(self, path=None):
        """With a path the demonstrations are still there the next time."""
        self.path, self.lessons, self.layers, self.damaged = path, [], None, False
        self.progress = np.zeros(3, np.float32)     # of the training: part done, first and last mistake
        if path and path.exists():
            try:
                with path.open("rb") as raw, np.load(raw) as file:          # closed in any case, otherwise it could not be moved
                    self.lessons = [(file[f"seen{i}"], file[f"done{i}"]) for i in range(len(file.files) // 2)]
            except Exception:           # whatever is wrong with the file, the map can still be used
                self.damaged = True
                with suppress(OSError):
                    path.replace(path.with_suffix(".damaged"))

    def add(self, seen, done):
        """One demonstration. Moments without a key are left out, otherwise it would learn to stand around.

        It counts even if the file cannot be written, which raises an OSError.
        """
        seen, done = np.array(seen, float), np.array(done, float) / SCALE
        busy = done.any(1)
        if busy.any():
            self.lessons.append((seen[busy], done[busy]))
            if self.path:
                self.path.parent.mkdir(exist_ok=True)
                new = self.path.with_suffix(".new.npz")         # so that a sudden end never leaves half a file
                np.savez(new, **{f"{name}{i}": part for i, lesson in enumerate(self.lessons)
                                 for name, part in zip(("seen", "done"), lesson)})
                new.replace(self.path)

    def forget(self):
        self.lessons, self.layers = [], None
        if self.path:
            self.path.unlink(missing_ok=True)

    @property
    def seconds(self):
        return sum(len(done) for _, done in self.lessons) / RATE

    def train(self):
        """Finds the weights of all networks. This takes less than a second."""
        pairs = [pair for lesson in self.lessons for pair in (lesson, mirror(*lesson))]
        seen, done = (np.concatenate(part) for part in zip(*pairs))
        sizes = seen.shape[1], *self.SIZES, done.shape[1]
        self.progress[:] = 0
        weights, layers, start = fast.train(seen, done, sizes, self.NETS, self.STEPS, self.progress), [], 0
        for a, b in zip(sizes, sizes[1:]):
            table, bias = weights[:, start:start + a * b], weights[:, start + a * b:start + (a + 1) * b]
            layers.append((table.reshape(self.NETS, a, b), bias.reshape(self.NETS, 1, b)))
            start += (a + 1) * b
        self.layers = layers

    def act(self, seen):
        """Speeds ahead, to the left and around: what the networks say on average."""
        x = np.tile(np.asarray(seen, np.float32), (self.NETS, 1, 1))        # one line for each network
        for i, (table, bias) in enumerate(self.layers):
            x = x @ table + bias
            if i < len(self.layers) - 1:            # tanh, in the same short form as in learn.rs
                x = x.clip(-3, 3)
                x = x * (27 + x * x) / (27 + 9 * x * x)
        return np.clip(x.mean((0, 1)), (-1.2, -1.2, -1.2), (2, 1.2, 1.2)) * SCALE
