"""8. 장애물 피해 가기 (라이다)"""
# 라이다는 방향마다 가장 가까운 물건까지의 거리를 잽니다.
from robots import G1

robot = G1()
robot.map("물류창고")

while not robot.done:
    # 1. 인식: 목표의 방향, 그리고 방향마다 비어 있는 거리
    target = robot.target
    free = {}
    for angle in range(-75, 76, 15):
        free[angle] = robot.distance(angle, width=40)

    # 2. 판단: 충분히 빈 쪽 중에서 목표와 가까운 방향
    need = min(1.5, target.distance)
    ways = [angle for angle in free if free[angle] > need]
    if ways:
        way = min(ways, key=lambda a: abs(a - target.angle))
    else:
        way = max(free, key=free.get)

    # 3. 행동
    clear = abs(way) < 35 and free[0] > .6
    robot.move(ahead=.5 if clear else 0, turn=1.5 * way)
    robot.wait(.1)

robot.stop()
robot.hands_up()
