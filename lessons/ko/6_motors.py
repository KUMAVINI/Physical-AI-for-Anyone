"""6. 모터를 하나씩 직접 움직이기"""
# 로봇의 균형 잡기를 끄고 29개 모터를 스크립트가 맡습니다.
# 넘어지지 않게 시뮬레이터가 로봇을 줄에 매답니다.
# 시뮬레이션용이라 실제 로봇에서는 제대로 동작하지
# 않을 수 있습니다.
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
switcher.ReleaseMode()       # 균형 잡기 끄기

states = ChannelSubscriber("rt/lowstate", LowState_)
states.Init()
state = states.Read()
start = [motor.q for motor in state.motor_state]

publisher = ChannelPublisher("rt/lowcmd", LowCmd_)
publisher.Init()
command, crc, began = unitree_hg_msg_dds__LowCmd_(), CRC(), time.perf_counter()


def control():
    """1초에 500번: 모터마다 목표 각도와 당기는 힘을 정합니다."""
    passed = time.perf_counter() - began
    command.mode_pr, command.mode_machine = 0, state.mode_machine
    for i in range(29):
        motor = command.motor_cmd[i]
        motor.mode, motor.dq, motor.tau = 1, 0.0, 0.0
        # 용수철(kp)과 완충기(kd)의 세기
        motor.kp, motor.kd = (60.0, 2.0) if i < 15 else (40.0, 1.0)
        # 2초 동안 모든 관절을 0으로
        motor.q = start[i] * max(0, 1 - passed / 2)
    if passed > 2:           # 그다음 공중에서 걷기
        grow = min(1, (passed - 2) / 2)
        swing = grow * math.sin(math.pi * (passed - 2))
        for hip, knee, shoulder, side in ((0, 3, 15, 1),
                                          (6, 9, 22, -1)):
            command.motor_cmd[hip].q = -.5 * side * swing
            command.motor_cmd[knee].q = .7 * max(0, side * swing)
            command.motor_cmd[shoulder].q = .6 * side * swing
    # 이 확인값이 틀리면 로봇이 명령을 무시합니다
    command.crc = crc.Crc(command)
    publisher.Write(command)


thread = RecurrentThread(interval=.002, target=control, name="control")
thread.Start()
time.sleep(12)
thread.Wait()
switcher.SelectMode("ai")    # 다시 스스로 서기
