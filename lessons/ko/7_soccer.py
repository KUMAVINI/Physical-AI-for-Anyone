"""7. 공 찾아 골 넣기 (헤드 카메라)"""
# 피지컬 AI의 기본은 이 루프입니다.
# 1초에 10번, 인식하고, 판단하고, 행동합니다.
from robots import G1

robot = G1()
robot.map("축구장")
robot.say("골 넣으러 갑니다!")
ball = None

while not robot.done:
    # 1. 인식
    # 공이 발밑에 있으면 안 보입니다.
    # 그래서 마지막 위치를 기억합니다.
    ball = robot.find("공") or ball
    goal = robot.target         # 골대의 방향

    if not ball:
        robot.move(turn=25)     # 안 보이면 돌면서 찾기
    else:
        # 2. 판단: 공이 골대보다 왼쪽이면 +
        off = ball.angle - goal.angle

        # 3. 행동: 공과 골대가 나란해지게 옆으로,
        #    나란하면 앞으로
        near = ball.distance < 1
        robot.move(ahead=0 if near and abs(off) > 12 else 1,
                   left=.03 * off,
                   turn=1.5 * goal.angle)
    robot.wait(.1)

robot.stop()
robot.cheer()
