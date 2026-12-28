"""Furniture, vehicles and buildings, put together from the shapes in looks.py.

Everything is as big as in reality. Each thing also gets a few invisible boxes that the robot can bump into.
"""
from functools import lru_cache
import mujoco
import numpy as np
from robots.looks import Shape, arc, block, both, join, lathe, leaf, pipe, rod, sheet, stripe, tile

ROUND, BALL = mujoco.mjtGeom.mjGEOM_CYLINDER, mujoco.mjtGeom.mjGEOM_SPHERE
BLACK, STEEL, RUBBER = (.05, .05, .06), (.62, .64, .67), (.045, .045, .05)
WARM, CREAM, SAND = (1, .82, .58), (.95, .93, .89), (.80, .72, .60)


def room(stage, x0, x1, y0, y1, high, look="plaster", colour=CREAM, roof=("plaster", (.97, .97, .96)), window=False):
    """Walls and ceiling that can only be seen from inside, so that somebody outside can look into the room.

    With a `window` the wall at x1 is missing: that is where balcony() belongs.
    """
    x, y, long, deep = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0
    walls = [sheet(long, high).at(x, y1), sheet(long, high).at(x, y0, 0, 180), sheet(deep, high).at(x0, y, 0, 90)]
    stage.show(look, join(walls + [sheet(deep, high).at(x1, y, 0, -90)] * (not window)), colour=colour)
    stage.show(roof[0], tile(long, deep).at(x, y, high, lean=180), colour=roof[1])
    for half, pos in (((long / 2, .1, 1), (x, y1 + .1, 1)), ((long / 2, .1, 1), (x, y0 - .1, 1)), ((.1, deep / 2, 1), (x0 - .1, y, 1)),
                      ((.1, deep / 2, 1), (x1 + .1, y, 1))):
        stage.solid(half, pos)


# Living room

def sofa(stage, x, y, colour=(.60, .61, .60)):
    """For three. It stands at a wall behind it and looks towards -y."""
    soft = [block(2.3, .92, .20, .05, 3).at(z=.22), block(1.94, .20, .50, .08, 4, 4, .01).at(0, .36, .55)]
    soft += [block(.20, .94, .46, .08, 4, 4, .012).at(side * 1.06, 0, .36) for side in (-1, 1)]
    soft += [block(.645, .70, .17, .055, 4, 6, .028).at(k * .645, -.08, .41) for k in (-1, 0, 1)]
    soft += [block(.63, .17, .43, .075, 4, 6, .045).at(k * .645, .20, .70, lean=-13) for k in (-1, 0, 1)]
    stage.show("cloth", join(soft).at(x, y), colour=colour)
    for px, turn, tint in ((-.78, 18, (.80, .52, .30)), (.80, -14, (.33, .45, .47)), (.50, -26, (.90, .86, .78))):
        stage.show("cloth", block(.42, .13, .42, .06, 4, 8, .05).at(x + px, y + .05, .70, turn, 0, -24), colour=tint)
    stage.show("walnut", join([rod(.022, .13).at(x + a * 1.05, y + b * .36) for a in (-1, 1) for b in (-1, 1)]))
    stage.solid((1.16, .47, .25), (x, y, .27))
    stage.solid((1.16, .12, .20), (x, y + .36, .65))


def television(stage, x, y):
    """On a low cupboard at the wall y, looks towards +y."""
    stage.show("beech", join([block(2.1, .42, .36, .008, 1).at(z=.29)] + [block(.685, .02, .32, .005, 1).at(k * .695, .215, .29) for k in (-1, 0, 1)])
               .at(x, y + .24))
    stage.show("paint", join([rod(.015, .12).at(x + a * .9, y + .24 + b * .14) for a in (-1, 1) for b in (-1, 1)]
                             + [block(.12, .012, .012, .004, 1).at(x + k * .695, y + .475, .40) for k in (-1, 0, 1)]), colour=BLACK)
    stage.show("gloss", block(1.52, .05, .88, .012, 2).at(x, y + .06, 1.12), colour=(.03, .03, .035))
    stage.show("film", sheet(1.48, .84, whole=True).at(x, y + .087, .70, 180))
    stage.show("cloth", block(1.0, .10, .07, .025, 3).at(x, y + .30, .505), colour=(.16, .16, .17))
    stage.show("gloss", lathe([(0, 0), (.05, 0), (.05, 0), (.085, .07), (.08, .15), (.035, .22), (.04, .25)]).at(x + .88, y + .26, .47),
               colour=(.86, .84, .80))
    stage.show("matt", join([pipe([(0, 0, .2), (.02 * k, .015 * k, .45), (.05 * k, .04 * k, .72 - .05 * abs(k))], .003, 5) for k in (-2, -1, 0, 1, 2)])
               .at(x + .88, y + .26, .47), colour=(.52, .40, .28))
    books = ((.27, .19, .035, (.32, .42, .46)), (.25, .18, .03, (.86, .82, .74)), (.21, .15, .025, (.74, .42, .30)))
    height = .47
    for k, (a, b, c, tint) in enumerate(books):
        stage.show("matt", block(a, b, c, .004, 1).at(x - .85, y + .25, height + c / 2, 8 * k - 6), colour=tint)
        height += c
    stage.solid((1.05, .22, .24), (x, y + .23, .24))
    stage.solid((.76, .05, .44), (x, y + .06, 1.12))


def bookshelf(stage, x, y, turn=0, seed=3):
    """1 m wide and 1.8 m high, open towards -y."""
    random, wide, books = np.random.default_rng(seed), 1.0, {}
    boards = [block(wide, .30, .025, .003, 1).at(z=z) for z in (.10, .50, .88, 1.24, 1.58, 1.80)]
    boards += [block(.025, .30, 1.76, .003, 1).at(side * wide / 2, 0, .93) for side in (-1, 1)]
    stage.show("beech", join(boards).at(x, y, 0, turn))
    tints = (.78, .74, .66), (.30, .38, .42), (.62, .32, .24), (.86, .84, .80), (.42, .47, .36), (.20, .21, .24), (.80, .62, .34)
    for level, free in ((.10, .34), (.50, .32), (.88, .30), (1.24, .28), (1.58, .19)):
        place = -.47
        while place < random.uniform(.05, .40):
            thick, high = random.uniform(.018, .045), free * random.uniform(.62, .92)
            books.setdefault(int(random.integers(len(tints))), []).append(
                block(thick, random.uniform(.15, .22), high, .003, 1).at(place + thick / 2, 0, level + .013 + high / 2))
            place += thick + .002
    for k, parts in books.items():
        stage.show("matt", join(parts).at(x, y, 0, turn), colour=tints[k])
    stage.solid((.5, .15, .92), (x, y, .92), quat=[np.cos(np.radians(turn) / 2), 0, 0, np.sin(np.radians(turn) / 2)])


def plant(stage, x, y, high=1.35, leaves=15):
    pot = lathe([(0, 0), (.13, 0), (.13, 0), (.175, .02), (.19, .32), (.19, .32), (.175, .32), (.165, .27)])
    stage.show("matt", pot.at(x, y), colour=(.88, .86, .82))
    stage.show("matt", rod(.165, .02).at(x, y, .26), colour=(.16, .11, .08))
    green, stems = [], []
    for k in range(leaves):
        part, turn = (k + .5) / leaves, k * 137.5
        reach, top = .34 - .22 * part, .42 + (high - .42) * part
        a, b = np.cos(np.radians(turn)), np.sin(np.radians(turn))
        stems.append(pipe([(0, 0, .26), (a * reach * .25, b * reach * .25, top * .65), (a * reach, b * reach, top)], .006, 6))
        green.append(leaf(.42 - .12 * part, .21 - .05 * part, .75 + .2 * (k % 3)).at(a * reach, b * reach, top, turn, -34 + 10 * (k % 3)))
    stage.show("paint", join(green).at(x, y), colour=(.20, .40, .17))
    stage.show("matt", join(stems).at(x, y), colour=(.28, .38, .18))
    stage.solid((.19, .16), (x, y, .16), kind=ROUND)


def lamp(stage, x, y):
    stage.show("paint", join([rod(.15, .02, 36), rod(.011, 1.42).at(z=.02)]).at(x, y), colour=BLACK)
    stage.show("cloth", both(lathe([(.22, 1.28), (.16, 1.60)], 40)).at(x, y), colour=(1, .90, .74))
    stage.show("glow", rod(.10, .16, 24, .05).at(x, y, 1.36), colour=WARM)
    stage.solid((.15, .8), (x, y, .8), kind=ROUND)


def balcony(stage, x, y0, y1, top, wide=3.8, high=2.3):
    """The wall at x is mostly a sliding window. These blocks keep the sun out everywhere else."""
    y = (y0 + y1) / 2
    left, right = y + wide / 2, y - wide / 2
    for a, b, c, d in ((left, y1 + .3, 0, top + .3), (y0 - .3, right, 0, top + .3), (right, left, high, top + .3)):
        stage.show("plaster", block(.22, b - a, d - c, .004, 1).at(x + .11, (a + b) / 2, (c + d) / 2), colour=CREAM)
    bars = [block(.09, wide, .05, .006, 1).at(z=z) for z in (.03, high - .025)]
    bars += [block(.07, .055, high, .006, 1).at(.02 * (-1) ** k, (k / 4 - .5) * (wide - .05), high / 2) for k in range(5)]
    stage.show("paint", join(bars).at(x + .06, y), colour=(.90, .90, .89))
    stage.show("steel", join([block(.03, .02, .22, .006, 1).at(x - .005, y + side * .06, 1.05) for side in (-1, 1)]))
    linen, drape = sheet(.95, high + .08, 8, .035), sheet(.50, high + .08, 6, .05)
    for side in (-1, 1):
        stage.show("cloth", both(linen).at(x - .12, y + side * (wide / 2 - .40), .02, -90), colour=(.97, .96, .93))
        stage.show("cloth", both(drape).at(x - .20, y + side * (wide / 2 + .12), .02, -90), colour=(.66, .63, .57))
    stage.show("paint", block(.16, y1 - y0 - .3, .05, .01, 2).at(x - .15, y, high + .12), colour=(.96, .96, .95))
    stage.show("concrete", tile(1.5, wide + 1.2).at(x + .97, y, -.03))
    stage.show("steel", join([block(.02, .02, 1.05, .004, 1).at(x + 1.65, y + k * .11, .52) for k in range(-22, 23)]
                             + [block(.05, wide + 1.2, .04, .012, 2).at(x + 1.65, y, 1.07)]), colour=(.45, .46, .48))


def door(stage, x, y, turn=90):
    """In a wall. Like the wall it can only be seen from inside."""
    parts = [sheet(1.06, 2.16).at(0, -.006), sheet(.90, 2.08).at(0, -.012)]
    stage.show("matt", parts[0].at(x, y, 0, turn), colour=(.84, .82, .78))
    stage.show("matt", parts[1].at(x, y, 0, turn), colour=(.97, .96, .94))
    lines = [sheet(.62, .012).at(0, -.014, z) for z in (.25, .95, 1.10, 1.90)] + \
            [sheet(.012, h).at(side * .31, -.014, z) for side in (-1, 1) for z, h in ((.25, .71), (1.10, .81))]
    stage.show("matt", join(lines).at(x, y, 0, turn), colour=(.80, .78, .75))
    stage.show("steel", (pipe([(.36, -.012, 1.0), (.36, -.055, 1.0), (.35, -.062, 1.0), (.25, -.062, 1.0)], .009)).at(x, y, 0, turn))


def picture(stage, look, x, y, z, wide, high, turn=0):
    """In a wooden frame on a wall."""
    stage.show("beech", block(wide + .05, .025, high + .05, .005, 1).at(0, -.013, z + high / 2).at(x, y, 0, turn))
    stage.show("matt", sheet(wide, high).at(0, -.0265, z).at(x, y, 0, turn), colour=(.97, .96, .94))
    stage.show(look, sheet(wide - .10, high - .10, whole=True).at(0, -.0275, z + .05).at(x, y, 0, turn))


def disc(radius, sides=48):
    """Flat on the floor."""
    edge = arc(0, 0, radius, 0, 360)
    points = np.concatenate([[(0., 0.)], edge])
    k = np.arange(1, len(edge))
    return Shape(np.concatenate([points, np.zeros((len(points), 1))], 1), np.tile((0., 0, 1), (len(points), 1)), points,
                 np.stack([np.zeros_like(k), k, k + 1], 1))


def wall_sign(wide, high):
    return both(sheet(wide, high, whole=True))


def toybox(stage, name, pos, size, colour, mass):
    """With a lid and two handles. It can be pushed."""
    body = stage.world.add_body(name=name, pos=pos)
    body.add_freejoint()
    lid = .09
    stage.show("paint", join([block(size - .03, size - .03, size - lid, .03, 3).at(z=-lid / 2), block(size, size, lid, .022, 3).at(z=size / 2 - lid / 2)]),
               body, colour)
    grips = [block(.13, .008, .035, .015, 3).at(0, side * (size / 2 - .013), size * .16) for side in (-1, 1)]
    stage.show("matt", join(grips + [grip.at(turn=90) for grip in grips]), body, tuple(part * .45 for part in colour))
    stage.solid([size / 2] * 3, [0, 0, 0], body, mass=mass, friction=[.5, .005, .0001])


# Warehouse

@lru_cache(None)
def pallet():
    """The common wooden one, 1.2 x 0.8 m."""
    boards = [block(1.2, wide, .022, 0).at(0, y, .133) for y, wide in ((-.327, .145), (-.18, .1), (0, .145), (.18, .1), (.327, .145))]
    boards += [block(.8, .145, .022, 0).at(x, 0, .111, 90) for x in (-.527, 0, .527)]
    boards += [block(.145, wide, .078, 0).at(x, y, .061) for x in (-.527, 0, .527) for y, wide in ((-.35, .1), (0, .145), (.35, .1))]
    return join(boards + [block(1.2, .1, .022, 0).at(0, y, .011) for y in (-.35, 0, .35)])


def load(stage, x, y, z=0., turn=0., kind=0, seed=0, layers=3):
    """A pallet with something on it: boxes, crates, sacks, or boxes wrapped in film."""
    random = np.random.default_rng(seed)
    stage.show("pine", pallet().at(x, y, z, turn))
    parts, high = [], .146
    if kind == 1:
        for k in range(layers + 1):
            for a, b in ((-.3, -.2), (.3, -.2), (-.3, .2), (.3, .2)):
                parts += [block(.585, .385, .20, .012, 1).at(a, b, .25 + .215 * k), block(.60, .40, .03, .006, 1).at(a, b, .345 + .215 * k)]
        stage.show("paint", join(parts).at(x, y, z, turn), colour=((.16, .32, .62), (.70, .22, .16), (.30, .33, .36))[seed % 3])
        return .15 + .215 * (layers + 1)
    if kind == 2:
        for k in range(layers * 2):
            for a, b in ((-.3, -.2), (.3, -.2), (-.3, .2), (.3, .2)):
                parts.append(block(.56, .37, .115, .045, 3, 3, .012).at(a, b, .21 + .118 * k, random.uniform(-3, 3)))
        stage.show("cloth", join(parts).at(x, y, z, turn), colour=(.90, .88, .82))
        return .15 + .118 * layers * 2
    long, high = ((.40, .40), (.60, .40), (.40, .27))[seed % 3], (.30, .34, .24)[seed % 3]
    for k in range(layers):
        for a in np.arange(round(1.2 / long[0])) * long[0] - .6 + long[0] / 2:
            for b in np.arange(round(.8 / long[1])) * long[1] - .4 + long[1] / 2:
                if k == layers - 1 and kind == 0 and random.random() < .3:
                    continue
                parts.append(block(long[0] - .008, long[1] - .008, high - .004, .005, 1, whole=True)
                             .at(a, b, .146 + high * (k + .5), 180 * int(random.integers(2)) + random.uniform(-1.2, 1.2)))
    stage.show("carton", join(parts).at(x, y, z, turn), colour=((1, 1, 1), (.90, .86, .80), (1.0, .95, .86))[seed // 3 % 3])
    if kind == 3:
        stage.show("glass", block(1.22, .82, high * layers + .02, .03, 2, 3, -.012).at(x, y, z + .146 + high * layers / 2, turn), colour=(.86, .92, .96, .28))
    return .146 + high * layers


def rack(stage, x, y, side, bays=5, long=2.7, deep=1.1, seed=0):
    """Shelves for pallets, open towards the middle of the hall."""
    front, back, posts, braces, beams, plates = y - side * deep / 2, y + side * deep / 2, [], [], [], []
    label = sheet(.16, .07, whole=True)
    label.places = label.places * (.17, .16) + (.28, .30)       # where the picture of a carton has its bar code
    for k in range(bays + 1):
        a = x + k * long
        posts += [block(.09, .07, 4.5, 0).at(a, b, 2.25) for b in (front, back)] + [block(.14, .12, .01, 0).at(a, b, .005) for b in (front, back)]
        for z in np.arange(.3, 4.1, .75):
            braces.append(pipe([(a, front, z), (a, back, z + .7 * (-1) ** round(z / .75))] if z > .5 else [(a, front, z), (a, back, z)], .014, 5))
    for k in range(bays):
        middle = x + (k + .5) * long
        for level, z in enumerate((0, 1.62, 3.12)):
            if z:
                beams += [block(long - .09, .05, .11, .004, 1).at(middle, b, z - .055) for b in (front, back)]
                plates += [label.at(middle + c, front - side * .027, z - .09, 0 if side > 0 else 180) for c in (-.7, .7)]
            for c in (-.66, .66):
                number = seed + 7 * k + 3 * level + (c > 0)
                if number % 11 != 4:
                    load(stage, middle + c, y, z, 0 if side > 0 else 180, (0, 0, 3, 1, 0, 2, 0)[number % 7], number, 3 - (level > 1) - number % 2 * (level > 0))
        stage.show(f"sign {'BA'[side > 0]}{k % 2 + 1}", both(sheet(.42, .42, whole=True)).at(middle - long / 2, front - side * .33, 2.55, -90))
        stage.show("steel", pipe([(middle - long / 2, front, 2.93), (middle - long / 2, front - side * .55, 2.99)], .012))
    stage.show("paint", join(posts), colour=(.10, .24, .52))
    stage.show("steel", join(braces))
    stage.show("paint", join(beams), colour=(.90, .38, .08))
    stage.show("carton", join(plates), colour=(1, 1, 1))
    for a in (x - .16, x + bays * long + .16):
        stage.show("hazard", block(.10, .16, .55, .02, 2).at(a, front, .275))
    stage.solid((bays * long / 2 + .1, deep / 2 + .02, 2.2), (x + bays * long / 2, y, 2.2))


def forklift(stage, x, y, turn=0):
    """It looks towards +x. Two metres long without its forks."""
    def at(shape):
        return shape.at(x, y, 0, turn)
    yellow = [block(1.15, .92, .42, .07, 3).at(-.05, 0, .50), block(.62, .80, .34, .09, 3, 3, .01).at(-.42, 0, .86)]
    yellow += [block(.62, .16, .10, .04, 3).at(.38, side * .42, .62) for side in (-1, 1)]
    stage.show("gloss", at(join(yellow)), colour=(.96, .62, .06))
    stage.show("paint", at(join([block(.42, .96, .78, .13, 4, 3, .02).at(-.76, 0, .66)])), colour=(.17, .18, .20))
    dark = [block(.46, .48, .12, .045, 3, 3, .012).at(-.34, 0, 1.08), block(.12, .46, .46, .05, 3, 3, .015).at(-.60, 0, 1.32, 0, -9)]
    dark += [block(.10, .09, 2.15, .01, 1).at(.66, side * .30, 1.15) for side in (-1, 1)] + [block(.07, .62, .09, .01, 1).at(.66, 0, z) for z in (.5, 1.3, 2.18)]
    dark += [pipe([(.42, side * .42, .65), (.30, side * .42, 1.95), (.22, side * .42, 2.06), (-.62, side * .42, 2.06), (-.72, side * .42, 1.95), (-.78, side * .42, 1.0)], .026)
             for side in (-1, 1)]
    dark += [block(.035, .84, .03, .008, 1).at(a, 0, 2.06) for a in np.linspace(-.58, .22, 7)]
    dark += [pipe([*(np.append(p, 0) for p in arc(0, 0, .15)), (.15, .0, 0), (.149, .013, 0)], .014).at(.16, 0, 1.12, 0, -28), pipe([(.16, 0, 1.12), (.30, 0, .78)], .018)]
    stage.show("paint", at(join(dark)), colour=BLACK)
    stage.show("steel", at(join([block(1.05, .11, .035, .01, 1).at(1.24, side * .24, .07) for side in (-1, 1)]
                                + [block(.035, .11, .55, .01, 1).at(.74, side * .24, .32) for side in (-1, 1)] + [block(.03, .80, .08, .01, 1).at(.735, 0, z) for z in (.32, .58)])))
    wheels, hubs = [], []
    for a, b, r in ((.42, .40, .25), (-.68, .38, .21)):
        for side in (-1, 1):
            wheels.append(lathe([(0, -.09), (r - .03, -.09), (r, -.06), (r, .06), (r - .03, .09), (0, .09)], 30).at(a, side * b, r, 0, 0, 90))
            hubs.append(lathe([(0, -.1), (r * .5, -.1), (r * .55, -.08), (r * .55, .08), (r * .5, .1), (0, .1)], 24).at(a, side * b, r, 0, 0, 90))
    stage.show("matt", at(join(wheels)), colour=RUBBER)
    stage.show("paint", at(join(hubs)), colour=(.86, .86, .84))
    stage.show("glow", at(join([block(.05, .11, .09, .02, 2).at(.36, side * .44, 1.62) for side in (-1, 1)])), colour=(1, .97, .88))
    stage.show("glow", at(rod(.045, .08, 16, .02).at(-.5, 0, 2.08)), colour=(1, .55, .1))
    angle = np.radians(turn)
    stage.solid((.98, .48, 1.0), (x, y, 1.0), quat=[np.cos(angle / 2), 0, 0, np.sin(angle / 2)])


def gate(stage, x, y, number, wide=2.7, high=3.0):
    """A place for trucks in the wall at x, seen from inside."""
    def at(shape):
        return shape.at(x, y, 0, -90)
    stage.show("shutter", at(sheet(wide, high).at(0, -.03)), colour=(.80, .82, .84))
    stage.show("paint", at(join([block(.16, .16, high + .1, .01, 1).at(side * (wide / 2 + .06), -.06, high / 2) for side in (-1, 1)]
                                + [block(wide + .28, .30, .34, .02, 2).at(0, -.12, high + .12)])), colour=(.22, .24, .27))
    stage.show("hazard", at(join([block(.20, .22, 1.1, .02, 2).at(side * (wide / 2 + .07), -.13, .55) for side in (-1, 1)])))
    stage.show("paint", at(join([rod(.065, 1.0, 24, .02).at(side * (wide / 2 + .10), -.75) for side in (-1, 1)])), colour=(.95, .72, .08))
    stage.show(f"dock {number}", at(sheet(.62, .62, whole=True).at(0, -.05, high + .42)))
    stage.show("paint", at(block(.16, .10, .34, .02, 2).at(wide / 2 + .42, -.06, 1.75)), colour=BLACK)
    stage.show("glow", at(rod(.045, .02, 20).at(wide / 2 + .42, -.11, 1.66, lean=90)), colour=(.10, 1, .35))
    stage.show("paint", at(join([block(.50, .02, .04, .006, 1).at(k * .62 - .62, -.045, .32) for k in range(3)])), colour=(.12, .13, .15))
    for side in (-1, 1):
        stage.solid((.07, .5), (x - .75, y + side * (wide / 2 + .10), .5), kind=ROUND)


def column(stage, x, y, high):
    """A steel post of the hall with something around it that a truck may touch."""
    stage.show("paint", join([block(.03, .30, high, 0).at(side * .13, 0, high / 2) for side in (-1, 1)] + [block(.24, .02, high, 0).at(0, 0, high / 2)]).at(x, y),
               colour=(.60, .63, .66))
    stage.show("hazard", lathe([(.24, .02), (.255, .035), (.255, 1.15), (.24, 1.165), (.20, 1.165)], 40).at(x, y))
    stage.show("steel", join([block(.56, .56, .02, .004, 1).at(z=.01)] + [rod(.016, .05, 6).at(a * .23, b * .23) for a in (-1, 1) for b in (-1, 1)]).at(x, y))
    stage.solid((.26, high / 2), (x, y, high / 2), kind=ROUND)


def parcel(stage, name, pos, half, mass, colour=(1, 1, 1)):
    """A box that can be pushed over."""
    body = stage.world.add_body(name=name, pos=pos)
    body.add_freejoint()
    stage.show("carton", block(*np.multiply(half, 2), .007, 2, whole=True), body, colour)
    stage.solid(half, [0, 0, 0], body, mass=mass, friction=[.5, .005, .0001])


def ceiling(stage, x0, x1, wide, high):
    """Beams and lamps, only their lower sides: seen from above they are not there and throw no shadow."""
    stage.show("paint", join([tile(.16, 2 * wide).at(x, 0, high - .30, lean=180) for x in np.arange(x0 + 1.5, x1, 3.)]), colour=(.46, .49, .53))
    lamps = [(x, y) for x in np.arange(x0 + 2, x1 - 1, 2.6) for y in (-1.7, 1.7)]
    stage.show("paint", join([tile(1.6, .22).at(x, y, high - .84, lean=180) for x, y in lamps]), colour=(.80, .81, .82))
    stage.show("glow", join([tile(1.5, .12).at(x, y, high - .85, lean=180) for x, y in lamps]), colour=(1, 1, .97))


# Football

def goal(stage, x, wide, high, deep=.85, line=.05):
    """At the line x, open towards -x."""
    side, up = wide / 2, .35
    frame = [pipe([(x, s * side, 0), (x, s * side, high)], line, 24) for s in (-1, 1)] + [pipe([(x, -side - line, high), (x, side + line, high)], line, 24)]
    stage.show("gloss", join(frame), colour=(.96, .96, .96))
    thin = [pipe([(x, s * side, high), (x + up, s * side, high - .02), (x + deep, s * side, .03), (x, s * side, .03)], .018, 10) for s in (-1, 1)]
    stage.show("gloss", join(thin + [pipe([(x + deep, -side, .03), (x + deep, side, .03)], .018, 10)]), colour=(.90, .90, .90))
    # The strings hang a little between the frame.
    def back(a, b):
        sag = .07 * np.sin(np.pi * b) * np.sin(np.pi * (a / side + 1) / 2)
        return (x + up + (deep - up) * b + sag, a, (high - .02) * (1 - b) + .03 * b)
    across, down = np.linspace(-side, side, round(wide / .13) + 1), np.linspace(0, 1, round(high / .13) + 1)
    strings = [[back(a, b) for b in down[::2]] for a in across] + [[back(a, b) for a in across[::3]] for b in down]
    strings += [[(x, a, high), back(a, 0)] for a in across] + [[(x + up * k, -side, high - .02 * k), (x + up * k, side, high - .02 * k)] for k in (.35, .7)]
    for s in (-1, 1):
        for b in down[1:-1]:
            strings.append([(x, s * side, high * (1 - b)), (x + up + (deep - up) * b, s * side, high * (1 - b))])
        for k in np.arange(1, 7) / 7:
            top = high if k * deep < up else high * (1 - (k * deep - up) / (deep - up))
            strings.append([(x + k * deep, s * side, 0), (x + k * deep, s * side, top)])
    stage.show("matt", join([pipe(string, .005, 3) for string in strings]), colour=(.95, .95, .95))
    for s in (-1, 1):
        stage.solid((line, high / 2), (x, s * side, high / 2), kind=ROUND)
        stage.solid((deep / 2, .012, high * .4), (x + deep / 2, s * side, high * .4))
    stage.solid((.012, side, high * .4), (x + deep, 0, high * .4))


def stand(stage, x, y, turn, long, rows=7, seed=0):
    """Steps full of people that look towards -y, and a roof above them."""
    random = np.random.default_rng(seed)
    def at(shape):
        return shape.at(x, y, 0, turn)
    top = 1.0 + rows * .42
    stage.show("concrete", at(join([block(long, .16, 1.15, .01, 1).at(0, 0, .575)] + [block(long, .82, .42, 0).at(0, .45 + .8 * k, .82 + .42 * k) for k in range(rows)])),
               colour=(.86, .87, .90))
    for k in range(rows):
        row = sheet(long, .95).at(0, .52 + .8 * k, 1.02 + .42 * k, lean=-7)
        row.places = row.places + (random.uniform(0, 16), 0)
        stage.show(f"crowd {k % 3}", at(row))
    stage.show("steel", at(join([pipe([(-long / 2, -.02, 1.45), (long / 2, -.02, 1.45)], .022, 8)] + [rod(.018, .32, 8).at(a, -.02, 1.14) for a in np.arange(-long / 2, long / 2 + .1, 1.5)])))
    stage.show("paint", at(block(long + .4, .20, 2.6, .01, 1).at(0, .8 * rows + .75, top + .75)), colour=(.80, .82, .86))
    stage.show("paint", at(block(long + .6, .8 * rows + 1.2, .16, .05, 2).at(0, .4 * rows + .45, top + 2.15, lean=4)), colour=(.92, .93, .95))
    stage.show("glow", at(block(long + .5, .05, .05, .01, 1).at(0, -.16, top + 1.93)), colour=(1, .98, .92))


def floodlight(stage, x, y, turn, high=11.):
    def at(shape):
        return shape.at(x, y, 0, turn)
    stage.show("steel", at(lathe([(.20, 0), (.10, high)], 20)))
    stage.show("paint", at(block(2.6, .16, 1.7, .03, 2).at(0, -.12, high + .6, lean=18)), colour=(.30, .32, .36))
    stage.show("glow", at(join([block(.40, .06, .40, .06, 2).at(a, -.22, b) for a in np.linspace(-1, 1, 5) for b in (-.52, 0, .52)]).at(0, 0, high + .6, lean=18)),
               colour=(1, 1, .96))


def boards(stage, x0, x1, y0, y1, high=.62):
    """Advertising all around the pitch. The ball bounces off."""
    for x, y, long, turn in (((x0 + x1) / 2, y1, x1 - x0, 0), ((x0 + x1) / 2, y0, x1 - x0, 180), (x0, (y0 + y1) / 2, y1 - y0, 90), (x1, (y0 + y1) / 2, y1 - y0, -90)):
        stage.show("board", sheet(long, high - .05).at(0, -.012, .03).at(x, y, 0, turn))
        stage.show("paint", block(long + .1, .08, high, .012, 2).at(0, .032, high / 2).at(x, y, 0, turn), colour=(.10, .11, .13))
        along = np.array([long / 2, .05]) if turn % 180 == 0 else np.array([.05, long / 2])
        stage.solid((*along, high / 2), (x + .04 * np.sign(x1 - x0) * (turn == -90) - .04 * (turn == 90), y + .04 * (turn == 0) - .04 * (turn == 180), high / 2))


def pitch(stage, x0, x1, half):
    """The white lines, as on the fields where humanoid robots play: 14 x 9 m."""
    wide, z, middle = .06, .01, (x0 + x1) / 2
    lines = [stripe([(x0, -half), (x1, -half), (x1, half), (x0, half)], wide, True), stripe([(middle, -half), (middle, half)], wide),
             stripe(arc(middle, 0, 1.5), wide, True), tile(.14, .14).at(middle, 0)]
    for x, way in ((x1, -1), (x0, 1)):
        for long, side in ((1., 2.), (3., 3.)):
            lines += [stripe([(x + way * long, -side - wide / 2), (x + way * long, side + wide / 2)], wide)]
            lines += [stripe([(x, s * side), (x + way * long, s * side)], wide) for s in (-1, 1)]
        lines += [tile(.12, .12).at(x + way * 2.1, 0), stripe(arc(x + way * 2.1, 0, 1.3, *((136, 224) if way < 0 else (-44, 44))), wide)]
        for s in (-1, 1):
            start = {(-1, -1): 90, (-1, 1): 180, (1, -1): 0, (1, 1): 270}[way, s]
            lines.append(stripe(arc(x, s * half, .5, start, start + 90), wide))
    stage.show("chalk", join(lines).at(z=z))


def flag(stage, x, y, colour=(.93, .75, .10)):
    stage.show("paint", rod(.014, 1.25, 12).at(x, y), colour=(.95, .95, .93))
    stage.show("cloth", both(sheet(.34, .24, 1, .03)).at(.18, 0, .98).at(x, y, 0, 25), colour=colour)


def ball(stage, name, pos, radius=.11):
    """The classic one: 12 black and 20 white patches with seams between them."""
    golden, patches = (1 + 5 ** .5) / 2, {5: [], 6: []}
    tips = np.array([p for a in (-1, 1) for b in (-golden, golden) for p in ((0, a, b), (a, b, 0), (b, 0, a))])
    near = np.linalg.norm(tips[:, None] - tips, axis=2) < 2.1       # neighbours are 2 apart
    corners = np.array([(2 * tips[i] + tips[j]) / 3 for i in range(12) for j in range(12) if near[i, j] and i != j])
    middles = [*tips] + [tips[[i, j, k]].mean(0) for i in range(12) for j in range(i) for k in range(j) if near[i, j] and near[j, k] and near[i, k]]
    for middle in middles:
        way = middle / np.linalg.norm(middle)
        edge = corners[np.argsort(-corners @ way)[:5 if len(patches[5]) < 12 else 6]]
        side = np.cross(way, edge[0])
        edge = edge[np.argsort(np.arctan2(edge @ np.cross(way, side), edge @ side))]
        centre, points, faces, steps = edge.mean(0), [], [], 6
        for a, b in zip(edge, np.roll(edge, -1, 0)):
            start = len(points)
            for i in range(steps + 1):
                part = i / steps
                for k in range(i + 1):
                    spot = centre + part * (a + (b - a) * (k / i if i else 0) - centre)
                    spot = spot / np.linalg.norm(spot)
                    points.append(np.append(spot * (1 - .035 * part ** 6), part))
            for i in range(steps):
                row, below = start + i * (i + 1) // 2, start + (i + 1) * (i + 2) // 2
                faces += [(row + k, below + k, below + k + 1) for k in range(i + 1)] + [(row + k, below + k + 1, row + k + 1) for k in range(i)]
        points = np.array(points)
        outward = points[:, :3] - way * (points[:, :3] @ way)[:, None]
        normals = points[:, :3] + outward * (points[:, 3:] ** 5) * 1.3
        faces = np.array(faces)
        a, b, c = (points[faces[:, k], :3] for k in range(3))
        wrong = (np.cross(b - a, c - a) * way).sum(1) < 0
        faces[wrong] = faces[wrong][:, ::-1]
        patches[len(edge)].append(Shape(points[:, :3], normals / np.linalg.norm(normals, axis=1, keepdims=True), points[:, :2], faces))
    body = stage.world.add_body(name=name, pos=pos)
    body.add_freejoint()
    for count, colour in ((6, (.95, .95, .94)), (5, (.06, .06, .07))):
        stage.show("paint", join(patches[count]).at(size=radius), body, colour)
    # It is a little slowed down by the grass.
    stage.solid([radius], [0, 0, 0], body, kind=BALL, mass=.43, condim=6, friction=[.8, .01, .006])


def cone(stage, name, pos):
    body = stage.world.add_body(name=name, pos=pos)
    body.add_freejoint()
    stage.show("paint", join([block(.28, .28, .024, .011, 2).at(z=-.008), lathe([(.105, 0), (.085, .11)], 30), lathe([(.065, .22), (.032, .40), (.026, .42), (0, .42)], 30)]),
               body, (.96, .33, .06))
    stage.show("paint", lathe([(.0855, .11), (.0655, .22)], 30), body, (.96, .96, .95))
    stage.solid((.14, .14, .015), [0, 0, 0], body, mass=.5)
    for k in range(3):
        stage.solid((.095 - .024 * k, .06), [0, 0, .07 + .12 * k], body, kind=ROUND, mass=.05)
