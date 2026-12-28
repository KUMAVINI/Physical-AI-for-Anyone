"""The places where the robot can be, and a mission in each of them. What stands there comes from things.py."""
import numpy as np
from robots import things
from robots.language import every
from robots.looks import arc, block, join, rod, stripe, tile

RED, BLUE, YELLOW, GREEN = (.80, .10, .09), (.13, .33, .72), (.95, .70, .10), (.16, .60, .30)
SUN, LAMP = (1, .95, .87), (1, .98, .94)


def put(robot, name, x, y, z, yaw=0.):
    joint = robot.data.joint(robot.model.body(name).jntadr[0])
    joint.qpos[:], joint.qvel[:] = (x, y, z, np.cos(yaw / 2), 0, 0, np.sin(yaw / 2)), 0


class Map:
    """An empty studio with nothing to do."""
    name, title, task, praise = "studio", "스튜디오", "", ""
    view = 204, -10, 2.9    # where the camera begins: its direction, how steep it looks, how far away it is
    things = {}             # what the robot recognises. name: (half its size, its body or its place)
    gentle = False          # nothing should be touched

    def build(self, stage):
        """Adds everything to the model. The physical floor is already there."""
        stage.around("sky studio", "sky room", 16000)
        stage.light([1.7, 1.7, 4.2], [0, 0, 0], 52000, (1, 1, 1), .12, body=stage.spec.body("pelvis"), classic=.55)
        stage.show("tiles", tile(80, 80))

    def arrange(self, robot, random):
        """The start. Without `random` it is always the same."""

    def focus(self, robot):
        """The places on the floor that the mission is about: what to go to, and where to bring it."""
        return np.zeros((2, 2))

    def done(self, robot):
        return False

    def where(self, robot, name):
        place = self.things[name][1]
        return robot.data.body(place).xpos.copy() if isinstance(place, str) else np.array(place, float)

    def marker(self, robot, name):
        """The place of something that the map can move, but not the robot."""
        return robot.data.mocap_pos[robot.model.body(name).mocapid[0]]


class Field(Map):
    """Half of a pitch of 14 x 9 metres, as it is used for humanoid robots."""
    name, title, task, praise = "field", "축구장", "공을 골대에 넣기", "골!"
    view = 14, -9, 3.6
    GOAL, WIDE = 6., 1.3
    things = {"공": ((.11, .11, .11), "ball"), "골대": ((.05, 1.3, .9), (6., 0, .9))}

    def build(self, stage):
        x0, x1 = self.GOAL - 14, self.GOAL
        stage.around("sky city", "sky", 21000)
        stage.light([-4, -6, 8], [0, 0, 0], 85000, SUN, .02, body=stage.spec.body("pelvis"), classic=.75)
        stage.show("concrete", tile(70, 60).at(z=-.01), colour=(.80, .80, .82))
        stage.show("grass", tile(17.4, 12).at(-1, 0))
        things.pitch(stage, x0, x1, 4.5)
        things.boards(stage, x0 - 1.6, x1 + 1.6, -5.9, 5.9)
        things.goal(stage, x1, 2 * self.WIDE, 1.8)
        for x in (x0, x1):
            for y in (-4.5, 4.5):
                things.flag(stage, x, y)
        for k, (x, y, turn, long) in enumerate(((x1 + 3.4, 0, -90, 12.6), (-1, 7.7, 0, 16.6), (-1, -7.7, 180, 16.6), (x0 - 3.4, 0, 90, 12.6))):
            things.stand(stage, x, y, turn, long, seed=k)
        for x, y, turn in ((x1 + 5.5, 9.8, -45), (x1 + 5.5, -9.8, -135), (x0 - 5.5, 9.8, 45), (x0 - 5.5, -9.8, 135)):
            things.floodlight(stage, x, y, turn)
        things.ball(stage, "ball", [2, 0, .11])
        for number, y in enumerate((1.9, -1.9)):
            things.cone(stage, f"cone{number}", [3.6, y, .02])

    def arrange(self, robot, random):
        x, y = (2., 0.) if random is None else random.uniform((1.7, -.7), (2.6, .7))
        put(robot, "ball", x, y, .11)

    def focus(self, robot):
        return np.array([robot.data.body("ball").xpos[:2], (self.GOAL + .4, 0)])

    def done(self, robot):
        x, y, _ = robot.data.body("ball").xpos
        return self.GOAL + .05 < x < self.GOAL + .9 and abs(y) < self.WIDE


class Depot(Map):
    name, title, task, praise = "depot", "물류창고", "부딪히지 않고 그린 존까지 가기", "도착!"
    view = 12, -11, 3.6
    gentle = True
    things = {"그린 존": ((.45, .45, .05), "zone"), "박스 1": ((.28, .28, .25), "box0"), "박스 2": ((.28, .28, .25), "box2"),
              "팔레트 1": ((.41, .61, .58), (2.5, 1.55, .58)), "팔레트 2": ((.41, .61, .58), (5.3, -1.55, .58)),
              "기둥": ((.26, .26, .6), (3.95, 0, .6)), "지게차": ((.5, .98, 1.), (8.7, 1.45, 1.))}
    STACKS = (2.6, -1.25), (5.2, 1.3)

    def build(self, stage):
        x0, x1, wide, high = -5., 10.2, 4.9, 6.
        stage.around("sky hall", "sky hall", 27000)
        stage.light([1.6, 1.1, 6], [0, 0, 0], 48000, LAMP, .25, body=stage.spec.body("pelvis"), classic=.5)
        stage.show("concrete", tile(x1 - x0, 2 * wide).at((x0 + x1) / 2))
        things.room(stage, x0, x1, -wide, wide, high, "panel", (.90, .92, .94), ("panel", (.62, .65, .68)))
        for side in (-1, 1):
            things.rack(stage, x0 + .9, side * 4.0, side, seed=20 * (side > 0))
            things.gate(stage, x1, side * 2.05, 1 + (side < 0))
        stage.show("exit", things.wall_sign(.62, .30).at(x1 - .03, 0, 2.55, -90))
        things.door(stage, x1, 0, -90)
        things.ceiling(stage, x0, x1, wide, high)
        yellow = [stripe([(x0 + .5, y), (x1 - 1.2, y)], .09) for y in (-3.15, 3.15)] + [stripe([(x1 - 1.2, y), (x1 - 1.2, -y)], .09) for y in (3.15,)]
        stage.show("matt", join(yellow).at(z=.002), colour=(.93, .72, .10))
        stage.show("matt", join([tile(.32, 1.9).at(x, 0) for x in np.arange(-2.9, -1.2, .62)]).at(z=.002), colour=(.90, .90, .88))
        things.column(stage, 3.95, 0, high)
        for x, y, kind, number in ((2.5, 1.55, 3, 0), (5.3, -1.55, 0, 3)):
            top = things.load(stage, x, y, 0, 90, kind, number, 3)
            stage.solid((.41, .61, top / 2), (x, y, top / 2))
        for k in range(6):
            stage.show("pine", things.pallet().at(-3.5, 2.1, .146 * k, 3 * (k % 3) - 2))
        stage.solid((.62, .42, .44), (-3.5, 2.1, .44))
        things.forklift(stage, 8.7, 1.45, 90)
        for number in range(len(self.STACKS)):
            things.parcel(stage, f"box{2 * number}", [0, 0, .25], (.28, .28, .25), 4)
            things.parcel(stage, f"box{2 * number + 1}", [0, 0, .7], (.22, .24, .2), 2, (1, .95, .86))
        zone = stage.world.add_body(name="zone", mocap=True, pos=[7.2, 0, 0])
        stage.show("glow", join([stripe(arc(0, 0, .43), .05, True), stripe(arc(0, 0, .28), .02, True)]).at(z=.005), zone, (.15, .95, .45))
        stage.show("matt", things.disc(.41).at(z=.004), zone, (.20, .62, .36))
        stage.show("glass", rod(.44, 1.1, 48), zone, (.20, 1, .50, .13))

    def arrange(self, robot, random):
        for number, (x, y) in enumerate(self.STACKS):
            put(robot, f"box{2 * number}", x, y, .25, .1)
            put(robot, f"box{2 * number + 1}", x, y, .7, .35)
        self.marker(robot, "zone")[:] = 7.2, 0. if random is None else random.uniform(-1.9, 1.9), 0

    def focus(self, robot):
        return np.array([self.marker(robot, "zone")[:2]] * 2)

    def done(self, robot):
        return np.hypot(*(robot.data.qpos[:2] - self.focus(robot)[0])) < .4


class Living(Map):
    name, title, task, praise = "living", "거실", "빨간 박스를 초록 매트로 밀기", "미션 클리어!"
    view = 13, -12, 3.4
    things = {"빨간 박스": ((.24, .24, .24), "red"), "파란 박스": ((.2, .2, .2), "blue"), "노란 박스": ((.2, .2, .2), "yellow"),
              "초록 매트": ((.7, .7, .02), "mat"), "소파": ((1.16, .47, .4), (2.7, 2.4, .4)), "화분": ((.3, .3, .6), (5.25, 2.35, .6))}

    def build(self, stage):
        x0, x1, wide, high = -2.8, 6., 2.9, 2.5
        stage.around("sky city", "sky room", 19000)
        # The sun shines through the window only: a narrow light from far away.
        stage.light([x1 + 9.6, 2.6, 8.4], [x1 - 1.9, -.3, 0], 1.1e7, (1, .90, .74), .02, angle=11, classic=.6)
        stage.light([.6, .8, 4], [0, 0, 0], 16000, LAMP, .25, body=stage.spec.body("pelvis"), classic=.45)
        stage.show("oak", tile(x1 - x0, 2 * wide).at((x0 + x1) / 2))
        things.room(stage, x0, x1 + .02, -wide, wide, high, window=True)
        things.balcony(stage, x1, -wide, wide, high)
        things.door(stage, x0, -1.7, 90)
        things.sofa(stage, 2.7, wide - .50)
        things.television(stage, 2.5, -wide)
        things.bookshelf(stage, x0 + .19, 2.1, 90)
        things.plant(stage, 5.25, 2.35)
        things.lamp(stage, 1.05, 2.52)
        things.picture(stage, "art 0", 2.15, wide, 1.32, .84, .64)
        things.picture(stage, "art 1", 3.15, wide, 1.32, .84, .64)
        stage.show("carpet", tile(2.6, 1.8, whole=True).at(.1, 0, .004))
        stage.show("glow", block(1.3, .5, .03, .01, 1).at(1.6, 0, high - .02), colour=(1, .98, .94))
        mat = stage.world.add_body(name="mat", mocap=True, pos=[4.1, 0, 0])
        stage.show("pile", block(1.4, 1.4, .012, .005, 1).at(z=.002), mat, (.13, .42, .22))
        stage.show("pile", tile(1.24, 1.24).at(z=.010), mat, (.24, .68, .36))
        things.toybox(stage, "red", [1.7, 0, .24], .48, RED, 2.5)
        things.toybox(stage, "blue", [2.7, 1.2, .2], .40, BLUE, 2)
        things.toybox(stage, "yellow", [2.5, -1.7, .2], .40, YELLOW, 2)

    def arrange(self, robot, random):
        x, y, goal = (1.7, 0., 0.) if random is None else random.uniform((1.5, -.6, -.7), (2., .6, .7))
        put(robot, "red", x, y, .24)
        put(robot, "blue", 2.75, 1.42, .2, .5)
        put(robot, "yellow", 2.5, -1.7, .2, -.4)
        self.marker(robot, "mat")[:] = 4.1, goal, 0

    def focus(self, robot):
        return np.array([robot.data.body("red").xpos[:2], self.marker(robot, "mat")[:2]])

    def done(self, robot):
        box, mat = self.focus(robot)
        return np.abs(box - mat).max() < .5


MAPS = {place.name: place() for place in (Map, Field, Depot, Living)}


def find(name):
    """By its name or by the end of its title in any language: 창고 is enough for 물류창고."""
    name = name.lower()
    return next((place for place in MAPS.values() if name and (name == place.name or any(
        title.endswith(name) for title in every(place.title)))), None)
