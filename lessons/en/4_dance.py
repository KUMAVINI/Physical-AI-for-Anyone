"""4. Make your own dance"""
# pose(seconds, joint=angle) moves the arms and the waist.
# With its legs the robot keeps the balance on its own.
from robots import G1

robot = G1()
robot.say("Music, please!")

for i in range(3):
    robot.pose(.6, waist_yaw=25,
               left_shoulder_roll=70, left_elbow=40,
               right_shoulder_roll=-15, right_elbow=-20)
    robot.pose(.6, waist_yaw=-25,
               left_shoulder_roll=15, left_elbow=-20,
               right_shoulder_roll=-70, right_elbow=40)

robot.pose(.8, waist_yaw=0,
           left_shoulder_roll=15, left_elbow=55,
           right_shoulder_roll=-15, right_elbow=55)
robot.relax()
robot.bow()

# the names of all joints and their angles now
for name, angle in robot.joints.items():
    print(f"{name:22s}{angle:7.1f} degrees")
