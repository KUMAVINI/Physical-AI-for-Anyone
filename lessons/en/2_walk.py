"""2. Walk in a square"""
from robots import G1

robot = G1()
robot.home()          # start from the usual place

for number in range(1, 5):
    robot.say(f"Side {number}")
    robot.walk(1)     # 1 m forward, negative is back
    robot.turn(90)    # 90 degrees left, negative is right

x, y = robot.position
print(f"Back at: {x:.2f}, {y:.2f}")
print("The closer to 0, 0 the better.")
robot.hands_up()
