"""9. Find colours in the camera picture (pixels)"""
# This time it does not ask for names. It finds the
# red box and the green mat in the 19,200 pixels of the
# camera picture.
from robots import G1

robot = G1()
robot.map("living room")


def direction(points):
    """How far to the left these pixels are, in degrees"""
    rows, columns = points.nonzero()
    if len(columns) > 12:
        return 43 * (1 - columns.mean() / 80)


while not robot.done:
    # 1. Perceive
    picture = robot.picture().astype(int)
    red, green, blue = picture.transpose(2, 0, 1)
    box = direction((red > 2 * green) & (red > 2 * blue))
    mat = direction((green > 1.5 * red) & (green > 1.3 * blue))

    # 2. Decide and 3. act
    if box is None:
        robot.move(turn=25)
    elif mat is None:
        robot.move(ahead=.4, turn=box)
    else:
        robot.move(ahead=.4, left=.015 * (box - mat), turn=mat)
    robot.wait(.05)

robot.stop()
robot.clap()
