"""7. Find the ball and score (head camera)"""
# This loop is the heart of physical AI.
# 10 times a second it perceives, decides and acts.
from robots import G1

robot = G1()
robot.map("soccer field")
robot.say("I am going to score!")
ball = None

while not robot.done:
    # 1. Perceive
    # The ball is out of sight at its feet, so it
    # remembers the last place.
    ball = robot.find("ball") or ball
    goal = robot.target         # way to the goal

    if not ball:
        robot.move(turn=25)     # turn and look
    else:
        # 2. Decide: + if the ball is to the left
        #    of the goal
        off = ball.angle - goal.angle

        # 3. Act: sideways until ball and goal are
        #    in line, then forward
        near = ball.distance < 1
        robot.move(ahead=0 if near and abs(off) > 12 else 1,
                   left=.03 * off,
                   turn=1.5 * goal.angle)
    robot.wait(.1)

robot.stop()
robot.cheer()
