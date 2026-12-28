"""6. Move every motor yourself"""
# Turns the balance of the robot off and takes over all 29 motors.
# The simulator hangs the robot on a rope so that it cannot fall.
# It is for the simulation and may not work properly on
# a real robot.
import math
import time
from unitree_sdk2py.comm.motion_switcher.motion_switcher_client import MotionSwitcherClient
from unitree_sdk2py.core.channel import ChannelFactoryInitialize, ChannelPublisher, ChannelSubscriber
from unitree_sdk2py.idl.default import unitree_hg_msg_dds__LowCmd_
from unitree_sdk2py.idl.unitree_hg.msg.dds_ import LowCmd_, LowState_
from unitree_sdk2py.utils.crc import CRC
from unitree_sdk2py.utils.thread import RecurrentThread

ChannelFactoryInitialize(0)
switcher = MotionSwitcherClient()
switcher.SetTimeout(5.0)
switcher.Init()
switcher.ReleaseMode()       # balance off

states = ChannelSubscriber("rt/lowstate", LowState_)
states.Init()
state = states.Read()
start = [motor.q for motor in state.motor_state]

publisher = ChannelPublisher("rt/lowcmd", LowCmd_)
publisher.Init()
command, crc, began = unitree_hg_msg_dds__LowCmd_(), CRC(), time.perf_counter()


def control():
    """500 times a second: where every motor should go, and how hard it pulls."""
    passed = time.perf_counter() - began
    command.mode_pr, command.mode_machine = 0, state.mode_machine
    for i in range(29):
        motor = command.motor_cmd[i]
        motor.mode, motor.dq, motor.tau = 1, 0.0, 0.0
        # strength of a spring (kp) and of a damper (kd)
        motor.kp, motor.kd = (60.0, 2.0) if i < 15 else (40.0, 1.0)
        # all joints to 0 within 2 seconds
        motor.q = start[i] * max(0, 1 - passed / 2)
    if passed > 2:           # then walk in the air
        grow = min(1, (passed - 2) / 2)
        swing = grow * math.sin(math.pi * (passed - 2))
        for hip, knee, shoulder, side in ((0, 3, 15, 1),
                                          (6, 9, 22, -1)):
            command.motor_cmd[hip].q = -.5 * side * swing
            command.motor_cmd[knee].q = .7 * max(0, side * swing)
            command.motor_cmd[shoulder].q = .6 * side * swing
    # the robot ignores a command if this checksum is wrong
    command.crc = crc.Crc(command)
    publisher.Write(command)


thread = RecurrentThread(interval=.002, target=control, name="control")
thread.Start()
time.sleep(12)
thread.Wait()
switcher.SelectMode("ai")    # stand on its own again
