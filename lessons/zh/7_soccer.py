"""7. 找到球并射门 (头部摄像头)"""
# 具身智能的基础就是这个循环。
# 每秒 10 次：感知、决策、行动。
from robots import G1

robot = G1()
robot.map("足球场")
robot.say("我要去进球啦！")
ball = None

while not robot.done:
    # 1. 感知
    # 球在脚边时看不见，所以记住最后的位置。
    ball = robot.find("球") or ball
    goal = robot.target         # 球门的方向

    if not ball:
        robot.move(turn=25)     # 看不见就转身寻找
    else:
        # 2. 决策：球在球门左边时为 +
        off = ball.angle - goal.angle

        # 3. 行动：横向移动，让球和球门对齐，
        #    对齐后前进
        near = ball.distance < 1
        robot.move(ahead=0 if near and abs(off) > 12 else 1,
                   left=.03 * off,
                   turn=1.5 * goal.angle)
    robot.wait(.1)

robot.stop()
robot.cheer()
