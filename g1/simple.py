"""The easy way to a first script: from g1 import G1

Underneath it is the official SDK, so this file also shows how to walk, talk and move the arms with it.
"""
import atexit
import time
from math import cos, degrees, hypot, radians, sin
from unitree_sdk2py.core.channel import ChannelFactoryInitialize, ChannelPublisher, ChannelSubscriber
from unitree_sdk2py.g1.audio.g1_audio_client import AudioClient
from unitree_sdk2py.g1.loco.g1_loco_client import LocoClient
from unitree_sdk2py.idl.default import unitree_hg_msg_dds__LowCmd_
from unitree_sdk2py.idl.unitree_go.msg.dds_ import SportModeState_
from unitree_sdk2py.idl.unitree_hg.msg.dds_ import LowCmd_, LowState_
from unitree_sdk2py.rpc.client import Client
from unitree_sdk2py.utils.crc import CRC
from unitree_sdk2py.utils.thread import RecurrentThread
from g1.robot import NAMES
import json


class Simulator(Client):
    """What only the simulation can do."""
    def __init__(self):
        super().__init__("hello", False)
        self._SetApiVerson("1.0.0.0")
        for number in (10, 11, 12):
            self._RegistApi(number, 0)

    def ask(self, number, **values):
        code, answer = self._Call(number, json.dumps(values))
        return json.loads(answer) if not code and answer else {}


class G1:
    def __init__(self):
        ChannelFactoryInitialize(0)
        self._state = self._place = None
        self._heading, self._goal = 0., None
        self._legs, self._voice, self._simulator = LocoClient(), AudioClient(), Simulator()
        for client in (self._legs, self._voice, self._simulator):
            client.SetTimeout(3.)
        self._legs.Init()
        self._voice.Init()
        self._readers = ChannelSubscriber("rt/odommodestate", SportModeState_), ChannelSubscriber("rt/lowstate", LowState_)
        self._readers[0].Init(self._see, 1)
        self._readers[1].Init(self._feel, 1)
        self._arms = None
        end = time.monotonic() + 3
        while not (self._state and self._place):
            if time.monotonic() > end:
                raise SystemExit("로봇을 찾지 못했어요. start.bat으로 시뮬레이터를 먼저 켜세요.")
            time.sleep(.02)
        atexit.register(self.stop)

    def _see(self, place):
        yaw = degrees(place.imu_state.rpy[2])
        self._heading += (yaw - self._heading + 180) % 360 - 180        # goes on after 180 instead of jumping to -180
        self._place = place

    def _feel(self, state):
        self._state = state

    # 걷기

    def walk(self, metres=1., speed=.5):
        """앞으로 몇 미터 걷습니다. 음수면 뒤로 걷습니다."""
        self.go(metres, 0, 0, speed)

    def side(self, metres=.5, speed=.25):
        """왼쪽으로 몇 미터 옆걸음합니다. 음수면 오른쪽입니다."""
        self.go(0, metres, 0, speed)

    def turn(self, degrees=90.):
        """제자리에서 왼쪽으로 돕니다. 음수면 오른쪽입니다."""
        self.go(0, 0, degrees)

    def go(self, ahead, left=0., turn=0., speed=.5):
        """지금 자리를 기준으로 앞으로, 왼쪽으로, 몇 도 돌아선 곳까지 갑니다."""
        (x, y), heading = self.position, self.heading
        if self._goal and hypot(self._goal[0] - x, self._goal[1] - y) < .3 and abs(self._goal[2] - heading) < 20:
            x, y, heading = self._goal              # so that small errors do not add up from step to step
        way = radians(heading)
        x, y = x + ahead * cos(way) - left * sin(way), y + ahead * sin(way) + left * cos(way)
        heading += turn
        self._goal, end = (x, y, heading), time.monotonic() + 5 + 3 * hypot(ahead, left) / speed + abs(turn) / 10
        while time.monotonic() < end and not self.fallen:
            way, turned = radians(self.heading), heading - self.heading
            dx, dy = x - self.position[0], y - self.position[1]
            left_over = hypot(dx, dy)
            if left_over < .05 and abs(turned) < 4:
                break
            pace = min(speed, max(.15, 1.2 * left_over)) / max(left_over, .05)
            rate = 0 if abs(turned) < 2 else max(-.6, min(.6, radians(2.5 * turned)))
            self._legs.Move(pace * (dx * cos(way) + dy * sin(way)), pace * (dy * cos(way) - dx * sin(way)), rate)
            time.sleep(.04)
        self.stop()
        self.wait(.5)

    def move(self, ahead=0., left=0., turn=0.):
        """stop()까지 계속 움직입니다. 앞과 왼쪽은 초당 미터, 회전은 초당 도입니다."""
        self._legs.Move(ahead, left, radians(turn), True)

    def stop(self):
        self._legs.StopMove()

    # 몸짓

    def gesture(self, name):
        """gestures.py에 있는 동작을 이름으로 합니다."""
        self.wait(self._simulator.ask(10, name=name).get("seconds", 0))

    def wave(self):
        self.gesture("wave")

    def bow(self):
        self.gesture("bow")

    def hands_up(self):
        self.gesture("hands_up")

    def clap(self):
        self.gesture("clap")

    def shake_hand(self):
        self.gesture("shake_hand")

    def high_five(self):
        self.gesture("high_five")

    def hug(self):
        self.gesture("hug")

    def cheer(self):
        self.gesture("cheer")

    def pose(self, seconds=1., **angles):
        """팔과 허리 관절을 몇 초에 걸쳐 원하는 각도로 옮기고 그대로 있습니다. 예: pose(1, left_elbow=90)"""
        joints = {NAMES.index(name): angle for name, angle in angles.items()}
        if any(joint < 12 for joint in joints):
            raise ValueError("다리는 균형을 잡느라 바빠서 pose()로 움직일 수 없어요.")
        if not self._arms:
            self._arms = ChannelPublisher("rt/arm_sdk", LowCmd_)
            self._arms.Init()
            self._crc, self._command = CRC(), unitree_hg_msg_dds__LowCmd_()
            for joint in range(12, 29):
                motor = self._command.motor_cmd[joint]
                motor.q, motor.kp, motor.kd = self._state.motor_state[joint].q, 60. if joint > 14 else 200., 3.
            self._command.motor_cmd[29].q = 1.          # how much of the arms belongs to this script
            self._sending = RecurrentThread(.02, target=self._send, name="arms")
            self._sending.Start()
        start = {joint: self._command.motor_cmd[joint].q for joint in joints}
        steps = max(1, round(seconds / .02))
        for step in range(1, steps + 1):
            part = step / steps
            part = part * part * (3 - 2 * part)
            for joint, angle in joints.items():
                self._command.motor_cmd[joint].q = start[joint] * (1 - part) + radians(angle) * part
            time.sleep(.02)

    def _send(self):
        self._command.crc = self._crc.Crc(self._command)
        self._arms.Write(self._command)

    def relax(self):
        """pose()를 끝내고 팔을 로봇에게 돌려줍니다."""
        if self._arms:
            self._sending.Wait(1.)
            self._arms.Close()
            self._arms = None
            self.wait(1)

    # 말과 얼굴

    def say(self, text):
        """로봇 머리 위에 말풍선을 띄웁니다."""
        self._voice.TtsMaker(str(text), 0)

    def light(self, red=0, green=0, blue=0):
        """머리 색을 0부터 255까지의 빨강, 초록, 파랑으로 바꿉니다. 모두 0이면 원래 색입니다."""
        self._voice.LedControl(red, green, blue)

    # 느끼기

    @property
    def position(self):
        """바닥 위의 자리 (x, y), 미터"""
        return self._place.position[0], self._place.position[1]

    @property
    def heading(self):
        """처음부터 왼쪽으로 돈 각도, 도"""
        return self._heading

    @property
    def tilt(self):
        """몸이 기운 각도, 도. 똑바로 서면 0입니다."""
        roll, pitch, _ = self._state.imu_state.rpy
        return degrees(hypot(roll, pitch))

    @property
    def fallen(self):
        return self.tilt > 50

    @property
    def joints(self):
        """관절 이름과 지금 각도, 도"""
        return {name: degrees(self._state.motor_state[i].q) for i, name in enumerate(NAMES)}

    # 시뮬레이션에서만 되는 것

    def home(self):
        """처음 자리에 똑바로 섭니다."""
        self._simulator.ask(11)
        self.wait(.3)
        self._heading, self._goal = 0., (0., 0., 0.)

    def get_up(self):
        """넘어진 자리에서 다시 섭니다."""
        self._simulator.ask(12)
        self.wait(.3)

    @staticmethod
    def wait(seconds):
        time.sleep(seconds)
