"""3. 感觉到被推"""
# 运行后，点击画面里的机器人推它一下。
from robots import G1

robot = G1()
robot.say("点我，推我一下！")

for i in range(400):         # 0.1 秒 × 400 次 = 40 秒
    if robot.fallen:
        robot.wait(1)
        robot.get_up()
        robot.say("我又站起来了。")
    elif robot.tilt > 4:     # 身体倾斜超过 4 度时
        print(f"倾斜了 {robot.tilt:.0f} 度")
        robot.light(255, 80, 60)
        robot.say("哎呀！")
        robot.wait(1)
        robot.light()
    robot.wait(.1)
