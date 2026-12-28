"""8. 避开障碍物 (激光雷达)"""
# 激光雷达测量各个方向上最近的物体有多远。
from robots import G1

robot = G1()
robot.map("物流仓库")

while not robot.done:
    # 1. 感知：目标的方向，以及每个方向上的空闲距离
    target = robot.target
    free = {}
    for angle in range(-75, 76, 15):
        free[angle] = robot.distance(angle, width=40)

    # 2. 决策：在足够空的方向中，选最接近目标的
    need = min(1.5, target.distance)
    ways = [angle for angle in free if free[angle] > need]
    if ways:
        way = min(ways, key=lambda a: abs(a - target.angle))
    else:
        way = max(free, key=free.get)

    # 3. 行动
    clear = abs(way) < 35 and free[0] > .6
    robot.move(ahead=.5 if clear else 0, turn=1.5 * way)
    robot.wait(.1)

robot.stop()
robot.hands_up()
