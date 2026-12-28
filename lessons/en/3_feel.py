"""3. Notice a push"""
# Run this, then click the robot to push it.
from robots import G1

robot = G1()
robot.say("Click me to push me!")

for i in range(400):         # 400 x 0.1 s = 40 s
    if robot.fallen:
        robot.wait(1)
        robot.get_up()
        robot.say("I am up again.")
    elif robot.tilt > 4:     # if it leans over 4 degrees
        print(f"leaning {robot.tilt:.0f} degrees")
        robot.light(255, 80, 60)
        robot.say("Whoa!")
        robot.wait(1)
        robot.light()
    robot.wait(.1)
