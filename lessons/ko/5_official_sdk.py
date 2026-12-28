"""5. 유니트리 공식 SDK로 걷기"""
# 여기부터는 실제 G1에 쓰는 코드와 같은 모양입니다.
# 지금까지 쓴 G1()도 속에서는 이렇게 일합니다.
# 시뮬레이션용이라 실제 로봇에서는 제대로 동작하지
# 않을 수 있습니다.
import time
from unitree_sdk2py.core.channel import ChannelFactoryInitialize, ChannelSubscriber
from unitree_sdk2py.g1.arm.g1_arm_action_client import G1ArmActionClient, action_map
from unitree_sdk2py.g1.loco.g1_loco_client import LocoClient
from unitree_sdk2py.idl.unitree_hg.msg.dds_ import LowState_

ChannelFactoryInitialize(0)

# 로봇이 1초에 500번 보내는 상태
state = ChannelSubscriber("rt/lowstate", LowState_)
state.Init()

legs = LocoClient()
legs.SetTimeout(5.0)
legs.Init()

arms = G1ArmActionClient()
arms.SetTimeout(5.0)
arms.Init()

# 앞으로 0.4 m/s, 멈추라고 할 때까지
legs.Move(0.4, 0, 0, True)
for i in range(4):
    time.sleep(1)
    message = state.Read()
    print(f"왼쪽 무릎 {message.motor_state[3].q:.2f} rad")
    print(f"앞뒤 기울기 {message.imu_state.rpy[1]:.2f} rad")
legs.StopMove()

time.sleep(1)
arms.ExecuteAction(action_map["high wave"])
