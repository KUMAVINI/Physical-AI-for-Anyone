"""8. Walk around obstacles (lidar)"""
# The lidar measures how far away the nearest thing is
# in many directions.
from robots import G1

robot = G1()
robot.map("warehouse")

while not robot.done:
    # 1. Perceive: where the target is, and how much room
    #    there is in every direction
    target = robot.target
    free = {}
    for angle in range(-75, 76, 15):
        free[angle] = robot.distance(angle, width=40)

    # 2. Decide: the way with enough room that is closest
    #    to the target
    need = min(1.5, target.distance)
    ways = [angle for angle in free if free[angle] > need]
    if ways:
        way = min(ways, key=lambda a: abs(a - target.angle))
    else:
        way = max(free, key=free.get)

    # 3. Act
    clear = abs(way) < 35 and free[0] > .6
    robot.move(ahead=.5 if clear else 0, turn=1.5 * way)
    robot.wait(.1)

robot.stop()
robot.hands_up()
