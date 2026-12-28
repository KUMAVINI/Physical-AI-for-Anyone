"""2. 走一个正方形"""
from robots import G1

robot = G1()
robot.home()          # 从初始位置开始

for number in range(1, 5):
    robot.say(f"第 {number} 条边")
    robot.walk(1)     # 前进 1 米，负数是后退
    robot.turn(90)    # 左转 90 度，负数是右转

x, y = robot.position
print(f"回到的位置：{x:.2f}, {y:.2f}")
print("越接近 0, 0 越准确。")
robot.hands_up()
