"""5. Walk with the official SDK of Unitree"""
# From here on the code looks like the code for a real G1.
# G1() from the lessons before works like this inside.
# It is for the simulation and may not work properly on
# a real robot.
import time
from unitree_sdk2py.core.channel import ChannelFactoryInitialize, ChannelSubscriber
from unitree_sdk2py.g1.arm.g1_arm_action_client import G1ArmActionClient, action_map
from unitree_sdk2py.g1.loco.g1_loco_client import LocoClient
from unitree_sdk2py.idl.unitree_hg.msg.dds_ import LowState_

ChannelFactoryInitialize(0)

# the state that the robot sends 500 times a second
state = ChannelSubscriber("rt/lowstate", LowState_)
state.Init()

legs = LocoClient()
legs.SetTimeout(5.0)
legs.Init()

arms = G1ArmActionClient()
arms.SetTimeout(5.0)
arms.Init()

# forward with 0.4 m/s until it is told to stop
legs.Move(0.4, 0, 0, True)
for i in range(4):
    time.sleep(1)
    message = state.Read()
    print(f"left knee {message.motor_state[3].q:.2f} rad")
    print(f"leaning forward {message.imu_state.rpy[1]:.2f} rad")
legs.StopMove()

time.sleep(1)
arms.ExecuteAction(action_map["high wave"])
