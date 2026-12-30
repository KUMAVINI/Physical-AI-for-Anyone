"""The easy way to a first script: from robots import G1

Underneath it is the official SDK, so this file also shows how to walk, talk and move the arms with it.
"""
import atexit
import json
import time
from collections import namedtuple
from math import atan2, cos, degrees, hypot, radians, sin
import numpy as np
from unitree_sdk2py.core.channel import ChannelFactoryInitialize, ChannelPublisher, ChannelSubscriber
from unitree_sdk2py.g1.audio.g1_audio_client import AudioClient
from unitree_sdk2py.g1.loco.g1_loco_client import LocoClient
from unitree_sdk2py.idl.default import unitree_hg_msg_dds__LowCmd_
from unitree_sdk2py.idl.unitree_go.msg.dds_ import SportModeState_
from unitree_sdk2py.idl.unitree_hg.msg.dds_ import LowCmd_, LowState_
from unitree_sdk2py.rpc.client import Client
from unitree_sdk2py.utils.crc import CRC
from unitree_sdk2py.utils.thread import RecurrentThread
from robots.eyes import HIGH, WIDE
from robots.language import every, tr
from robots.link import Listener
from robots.robot import NAMES

Thing = namedtuple("Thing", "name distance angle")      # metres, and degrees to the left


class Simulator(Client):
    """What only the simulation can do."""
    def __init__(self):
        super().__init__("simulator", False)
        self._SetApiVerson("1.0.0.0")
        for number in (10, 11, 12, 20, 21, 22, 23):
            self._RegistApi(number, 0)

    def ask(self, number, **values):
        code, answer = self._Call(number, json.dumps(values))
        if code:
            raise ValueError(tr("시뮬레이터가 답하지 못했어요 ({}): {}", code, values))
        return json.loads(answer) if answer else {}


class G1:
    def __init__(self):
        ChannelFactoryInitialize(0)
        self._state = self._place = None
        self._heading, self._goal, self._seen = 0., None, 0
        self._legs, self._voice, self._simulator = LocoClient(), AudioClient(), Simulator()
        for client in (self._legs, self._voice, self._simulator):
            client.SetTimeout(3.)
        self._legs.Init()
        self._voice.Init()
        self._readers = ChannelSubscriber("rt/odommodestate", SportModeState_), ChannelSubscriber("rt/lowstate", LowState_)
        self._readers[0].Init(self._see, 1)
        self._readers[1].Init(self._feel, 1)
        self._arms = self._camera = None
        end = time.monotonic() + 3
        while not (self._state and self._place):
            if time.monotonic() > end and self._simulator._Call(23, "{}")[0]:       # it only waits if the simulation pauses
                raise SystemExit(tr("로봇을 찾지 못했어요. start.bat으로 시뮬레이터를 먼저 켜세요."))
            time.sleep(.02)
        atexit.register(self.stop)

    def _see(self, place):
        yaw = degrees(place.imu_state.rpy[2])
        self._heading += (yaw - self._heading + 180) % 360 - 180        # goes on after 180 instead of jumping to -180
        self._place = place

    def _feel(self, state):
        self._state = state

    def _before(self, end):
        """Is it before this moment of the simulation? Its clock stands still during a pause, or because the window is closed."""
        last, self._seen = self._seen, self._state.tick
        return self._seen < end and (self._seen != last or not self._simulator._Call(23, "{}")[0])

    # Walking

    def walk(self, metres=1., speed=.5):
        """앞으로 몇 미터 걷습니다. 음수면 뒤로 걷습니다. | Walks forward, or back if it is negative."""
        self.go(metres, 0, 0, speed)

    def side(self, metres=.5, speed=.25):
        """왼쪽으로 몇 미터 옆걸음합니다. 음수면 오른쪽입니다. | Steps to the left, or right if it is negative."""
        self.go(0, metres, 0, speed)

    def turn(self, degrees=90.):
        """제자리에서 왼쪽으로 돕니다. 음수면 오른쪽입니다. | Turns left on the spot, or right if it is negative."""
        self.go(0, 0, degrees)

    def go(self, ahead, left=0., turn=0., speed=.5):
        """지금 자리를 기준으로 앞으로, 왼쪽으로, 몇 도 돌아선 곳까지 갑니다. | Goes there, seen from where it stands."""
        (x, y), heading = self.position, self.heading
        if self._goal and hypot(self._goal[0] - x, self._goal[1] - y) < .3 and abs(self._goal[2] - heading) < 20:
            x, y, heading = self._goal              # so that small errors do not add up from step to step
        way = radians(heading)
        x, y = x + ahead * cos(way) - left * sin(way), y + ahead * sin(way) + left * cos(way)
        heading += turn
        self._goal, end = (x, y, heading), self._state.tick + 1000 * (5 + 3 * hypot(ahead, left) / speed + abs(turn) / 10)
        while self._before(end) and not self.fallen:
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
        """stop()까지 계속 움직입니다. 앞과 왼쪽은 초당 미터, 회전은 초당 도입니다. | Goes on until stop(): m/s and degrees/s."""
        self._legs.Move(ahead, left, radians(turn), True)

    def stop(self):
        self._legs.StopMove()

    # Gestures

    def gesture(self, name):
        """gestures.py에 있는 제스처를 이름으로 실행합니다. | Any gesture of gestures.py by its name."""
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
        """팔과 허리 관절을 몇 초에 걸쳐 원하는 각도로 옮기고 그대로 있습니다. 예: pose(1, left_elbow=90)

        Moves joints of the arms and the waist to these angles within some seconds and keeps them there.
        """
        joints = {NAMES.index(name): angle for name, angle in angles.items()}
        if any(joint < 12 for joint in joints):
            raise ValueError(tr("다리는 균형을 잡느라 바빠서 pose()로 움직일 수 없어요."))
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
        """pose()를 끝내고 팔을 로봇에게 돌려줍니다. | Ends pose(): the arms belong to the robot again."""
        if self._arms:
            self._sending.Wait(1.)
            self._arms.Close()
            self._arms = None
            self.wait(1)

    # Speech and face

    def say(self, text):
        """로봇 머리 위에 말풍선을 띄웁니다. | A speech bubble above its head."""
        self._voice.TtsMaker(str(text), 0)

    def light(self, red=0, green=0, blue=0):
        """머리 색을 0부터 255까지의 빨강, 초록, 파랑으로 바꿉니다. 모두 0이면 원래 색입니다. | Colour of the head."""
        self._voice.LedControl(red, green, blue)

    # Feeling

    @property
    def position(self):
        """바닥 위의 자리 (x, y), 미터 | Its place on the floor in metres"""
        return self._place.position[0], self._place.position[1]

    @property
    def heading(self):
        """처음부터 왼쪽으로 돈 각도, 도 | How far it has turned left since the start, in degrees"""
        return self._heading

    @property
    def tilt(self):
        """몸이 기운 각도, 도. 똑바로 서면 0입니다. | How far it leans, in degrees"""
        roll, pitch, _ = self._state.imu_state.rpy
        return degrees(hypot(roll, pitch))

    @property
    def fallen(self):
        return self.tilt > 50

    @property
    def joints(self):
        """관절 이름과 지금 각도, 도 | Names of the joints and their angles in degrees"""
        return {name: degrees(self._state.motor_state[i].q) for i, name in enumerate(NAMES)}

    # Maps and missions

    def map(self, name):
        """맵을 바꿉니다: "축구장", "물류창고", "거실", "스튜디오" | "soccer field", "warehouse", "living room", "studio" """
        self._simulator.SetTimeout(20.)         # a slow computer needs a while to build a map
        try:
            self._simulator.ask(20, name=name)
        except ValueError:
            raise ValueError(tr("'{}' 맵은 없어요. 축구장, 물류창고, 거실, 스튜디오 중에서 고르세요.", name)) from None
        finally:
            self._simulator.SetTimeout(3.)
        self.wait(.3)
        self._heading, self._goal = 0., (0., 0., 0.)

    @property
    def done(self):
        """맵의 미션을 해냈으면 True | True when the mission is done"""
        return self._simulator.ask(23)["done"]

    @property
    def target(self):
        """미션의 목표 지점. 안 보여도 거리와 방향을 압니다. | Where the mission leads: target.distance, target.angle"""
        x, y = self._simulator.ask(23)["target"]
        x, y = x - self.position[0], y - self.position[1]
        return Thing(tr("목표"), hypot(x, y), (degrees(atan2(y, x)) - self.heading + 180) % 360 - 180)

    def see(self):
        """헤드 카메라에 보이는 물건들. 가까운 것부터 이름, 거리(미터), 왼쪽으로 몇 도인지 알려 줍니다.

        What the head camera sees, the nearest thing first: name, distance in metres, degrees to the left.
        """
        return [Thing(tr(thing["name"]), thing["distance"], thing["angle"]) for thing in self._simulator.ask(21)]

    def find(self, name):
        """그 이름의 물건이 보이면 거리와 방향을, 안 보이면 None을 줍니다. 예: find("공")

        One thing by its name in any language, or None if it is not in sight: find("ball")
        """
        return next((Thing(name, thing["distance"], thing["angle"]) for thing in self._simulator.ask(21)
                     if name.lower() in every(thing["name"])), None)

    def distance(self, angle=0., width=20.):
        """라이다로 잰, 그 방향에서 가장 가까운 물건까지의 거리. 최대 5미터이고 왼쪽이 + 각도입니다.

        The lidar: metres to the nearest thing in this direction, 5 at most. Angles to the left are positive.
        """
        return min(self._simulator.ask(22, angles=[angle + width * (i / 4 - .5) for i in range(5)]))

    def picture(self):
        """헤드 카메라 영상. 세로 120, 가로 160픽셀마다 빨강, 초록, 파랑이 0부터 255까지 들어 있습니다.

        The picture of the head camera: 120 rows of 160 pixels with red, green and blue from 0 to 255.
        """
        if not self._camera:
            self._camera = Listener("rt/simulator/picture")
        self._camera.sock.settimeout(3)
        try:
            return np.frombuffer(self._camera.newest(), np.uint8).reshape(HIGH // 2, WIDE // 2, 3)
        except TimeoutError:
            raise SystemExit(tr("카메라 영상이 오지 않았어요. 시뮬레이터 창이 켜져 있어야 합니다.")) from None

    # Only possible in the simulation

    def home(self):
        """처음 자리에 똑바로 섭니다. | Back to the start, upright."""
        self._simulator.ask(11)
        self.wait(.3)
        self._heading, self._goal = 0., (0., 0., 0.)

    def get_up(self):
        """넘어진 자리에서 다시 섭니다. | Upright again on the spot."""
        self._simulator.ask(12)
        self.wait(.3)

    def wait(self, seconds):
        """몇 초 기다립니다. 시뮬레이션을 일시 정지한 동안은 세지 않습니다. | Waits. A pause of the simulation does not count."""
        end = self._state.tick + 1000 * seconds
        time.sleep(seconds)
        while self._before(end - 100):
            time.sleep(.02)
