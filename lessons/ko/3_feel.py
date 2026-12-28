"""3. 밀면 알아채기"""
# 실행한 뒤에 화면 속 로봇을 클릭해서 밀어 보세요.
from robots import G1

robot = G1()
robot.say("저를 클릭해서 밀어 보세요!")

for i in range(400):         # 0.1초씩 400번, 40초 동안
    if robot.fallen:
        robot.wait(1)
        robot.get_up()
        robot.say("다시 일어났어요.")
    elif robot.tilt > 4:     # 몸이 4도 넘게 기울면
        print(f"{robot.tilt:.0f}도 기울었습니다")
        robot.light(255, 80, 60)
        robot.say("어이쿠!")
        robot.wait(1)
        robot.light()
    robot.wait(.1)
