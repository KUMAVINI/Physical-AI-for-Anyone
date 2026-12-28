"""4. 编一支自己的舞"""
# 用 pose(秒, 关节=角度) 移动手臂和腰。
# 腿由机器人自己用来保持平衡。
from robots import G1

robot = G1()
robot.say("音乐，起！")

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

# 所有关节的名称和当前角度
for name, angle in robot.joints.items():
    print(f"{name:22s}{angle:7.1f} 度")
