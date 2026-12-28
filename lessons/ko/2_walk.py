"""2. 네모 그리며 걷기"""
from robots import G1

robot = G1()
robot.home()          # 처음 자리에서 시작

for number in range(1, 5):
    robot.say(f"{number}번째 변")
    robot.walk(1)     # 앞으로 1 m, 음수면 뒤로
    robot.turn(90)    # 왼쪽으로 90도, 음수면 오른쪽

x, y = robot.position
print(f"돌아온 자리: {x:.2f}, {y:.2f}")
print("0, 0에 가까울수록 정확합니다.")
robot.hands_up()
