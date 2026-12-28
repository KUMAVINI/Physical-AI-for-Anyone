"""5. 用宇树官方 SDK 行走"""
# 从这里开始，代码的写法和真实 G1 上的一样。
# 之前用的 G1() 内部也是这样工作的。
# 这是给模拟用的，在真实机器人上可能无法正常运行。
import time
from unitree_sdk2py.core.channel import ChannelFactoryInitialize, ChannelSubscriber
from unitree_sdk2py.g1.arm.g1_arm_action_client import G1ArmActionClient, action_map
from unitree_sdk2py.g1.loco.g1_loco_client import LocoClient
from unitree_sdk2py.idl.unitree_hg.msg.dds_ import LowState_

ChannelFactoryInitialize(0)

# 机器人每秒发送 500 次的状态
state = ChannelSubscriber("rt/lowstate", LowState_)
state.Init()

legs = LocoClient()
legs.SetTimeout(5.0)
legs.Init()

arms = G1ArmActionClient()
arms.SetTimeout(5.0)
arms.Init()

# 以 0.4 m/s 前进，直到要求停止
legs.Move(0.4, 0, 0, True)
for i in range(4):
    time.sleep(1)
    message = state.Read()
    print(f"左膝 {message.motor_state[3].q:.2f} rad")
    print(f"前后倾斜 {message.imu_state.rpy[1]:.2f} rad")
legs.StopMove()

time.sleep(1)
arms.ExecuteAction(action_map["high wave"])
