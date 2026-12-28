"""4. 나만의 춤 만들기"""
# pose(초, 관절=각도)로 팔과 허리를 움직입니다.
# 다리는 로봇이 알아서 균형을 잡습니다.
from robots import G1

robot = G1()
robot.say("음악 큐!")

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

# 모든 관절의 이름과 지금 각도
for name, angle in robot.joints.items():
    print(f"{name:22s}{angle:7.1f}도")
