"""The computer inside of the robot: it keeps the balance, walks, moves the arms and answers the scripts."""
import json
import threading
import time
from collections import deque
from functools import partial
import mujoco
import numpy as np
from unitree_sdk2py.idl.default import unitree_go_msg_dds__SportModeState_
from unitree_sdk2py.idl.unitree_api.msg.dds_ import Request_, Response_, ResponseHeader_, ResponseStatus_
from g1 import FILES
from g1.gestures import GESTURES, OFFICIAL, Gesture
from g1.message import LowCmd, LowState
from g1.robot import JOINTS, STAND, STEP, Robot
from g1.walker import Walker

LEAST, MOST = np.array([-.5, -.3, -.6]), np.array([1., .3, .6])     # tested speeds: ahead, left (m/s), turn (rad/s)
TOGETHER = 1.7          # how much of these speeds at the same time, all of them would be 3
FASTER = np.array([1.5, 1., 2.5]) * .02     # how much they may change within one step of the policy
STANDS, SOFT, OFF, SCRIPT = "stands", "soft", "off", "script"       # who moves the motors: the policy, nobody, a script


class Refused(Exception):
    """With the number that the robot answers."""


class Brain(threading.Thread):
    def __init__(self, hub):
        super().__init__(daemon=True, name="robot")
        self.robot, self.walker, self.hub = Robot(), Walker(FILES / "walk"), hub
        self.ghost = mujoco.MjData(self.robot.model)
        self.lock, self.notes = threading.RLock(), deque(maxlen=50)
        self.count, self.now, self.paused, self.closing = 0, 0., False, False
        self.state, self.place = LowState(5), unitree_go_msg_dds__SportModeState_()     # 5: the G1 with 29 joints
        self.shove, self.shoved = np.zeros(3), 0.
        self.speech, self.spoken, self.volume = "", 0., 80
        self.face = self.robot.model.geom_rgba[self.robot.head].copy()
        self.home()
        services = {"sport": self.sport, "arm": self.arm, "motion_switcher": self.switcher, "voice": self.voice,
                    "hello": self.hello}
        hub.on |= {f"rt/api/{name}/request": partial(self.answer, name, action) for name, action in services.items()}
        hub.on |= {"rt/lowcmd": self.motors, "rt/arm_sdk": self.upper}

    # What the window and the scripts can ask for

    def home(self):
        self.get_up(0, 0, 0)

    def get_up(self, x=None, y=None, yaw=None):
        """Upright again on the spot. That is a shortcut of the simulation: the policy cannot get up from the floor."""
        with self.lock:
            place, robot = self.robot.data.qpos, self.robot
            robot.stand(*((place[0], place[1], robot.angles[2]) if x is None else (x, y, yaw)))
            self.walker.reset()
            self.mode, self.gesture, self.next, self.begun = STANDS, None, None, 0.
            self.wish, self.until, self.goal, self.mean, self.extra = (np.zeros(3), 0., *np.zeros((3, 3)))
            self.command = self.arms = None
            self.heard = self.arms_heard = -9.
            self.weight, self.target = np.zeros(JOINTS), STAND.copy()
            self.think()

    def move(self, ahead, left, turn, seconds=1.):
        with self.lock:
            wish = np.clip([ahead, left, turn], LEAST, MOST)
            self.wish = wish * min(1, TOGETHER / (np.abs(wish / MOST).sum() or 1))
            self.until = self.now + seconds

    def start_gesture(self, name):
        with self.lock:
            if self.gesture:
                self.gesture.release(self.now - self.begun)
            self.next = Gesture(name)
            return self.next.seconds

    def calm(self):
        """After a script: stop, and stand on its own again."""
        with self.lock:
            self.until = 0.
            if self.mode == SCRIPT:
                self.get_up()

    def push(self, x, y, newtons=90., seconds=.12):
        with self.lock:
            self.shove, self.shoved = np.array([x, y, 0]) / (np.hypot(x, y) or 1) * newtons, self.now + seconds

    def say(self, text):
        self.speech, self.spoken = text, self.now + 1.5 + .09 * len(text)

    def note(self, text):
        """For the person in front of the screen. The same thing is not repeated."""
        if not self.notes or self.notes[-1] != text:
            self.notes.append(text)

    # The loop

    def run(self):
        done = time.perf_counter()
        while not self.closing:
            now = time.perf_counter()
            if self.paused or now - done > .1:      # after a pause or a hiccup of the PC go on from now
                done = now
            while done < now:
                with self.lock:
                    self.tick()
                self.report()
                done += STEP
            time.sleep(.001)

    def tick(self):
        robot = self.robot
        if self.mode == STANDS and self.count % 10 == 0:
            if robot.fallen:
                self.mode = SOFT
                self.note("넘어졌어요! '일으켜 세우기'를 누르세요.")
            else:
                self.think()
        if self.mode == STANDS:
            robot.drive(*self.plan)
        elif self.mode == SCRIPT and self.command and self.now - self.heard < .2:
            on, motor = self.command.enabled[:JOINTS], self.command.motor[:JOINTS]
            robot.drive(motor["q"], motor["dq"], motor["tau"] * on, motor["kp"] * on, motor["kd"] * on)
        else:
            robot.drive(0, 0, 0, 0, 0 if self.mode == OFF else 3)
        robot.data.xfrc_applied[robot.torso][:3] = self.shove if self.now < self.shoved else 0
        robot.step()
        self.count += 1
        self.now = self.count * STEP

    def think(self):
        """50 times a second: where the joints should go next."""
        robot, walker = self.robot, self.walker
        data, yaw = robot.data, robot.angles[2]
        forward = np.array([[np.cos(yaw), np.sin(yaw)], [-np.sin(yaw), np.cos(yaw)]])
        self.move_arms()
        still = any(gesture and gesture.still for gesture in (self.gesture, self.next))
        wish = self.wish if self.now < self.until and not still else np.zeros(3)
        self.goal += np.clip(wish - self.goal, -FASTER, FASTER)
        self.mean += (np.append(forward @ data.qvel[:2], data.qvel[5]) - self.mean) * .06
        self.correct()
        # It was not trained for arms with a plan of their own and would try to walk after them. So it is told that they
        # are where it wants them, and that the body leans as far as their weight pulls.
        q, dq, down, weight = data.qpos[7:].copy(), data.qvel[6:].copy(), robot.down, self.weight
        if weight.any():
            q += weight * (self.target - q)
            dq *= 1 - weight
            self.ghost.qpos[:7], self.ghost.qpos[7:] = data.qpos[:7], q
            mujoco.mj_kinematics(robot.model, self.ghost)
            mujoco.mj_comPos(robot.model, self.ghost)
            down[:2] += forward @ (data.subtree_com[1] - self.ghost.subtree_com[1])[:2] / .65
        self.target = walker.step(q, dq, data.qvel[3:6].copy(), down, self.goal + self.extra)
        own, dq, tau, kp, kd = self.own
        self.plan = [a + weight * (b - a) for a, b in ((self.target, own), (0, dq), (0, tau), (walker.kp, kp),
                                                       (walker.kd, kd))]

    def correct(self):
        """The policy walks a little slower than it is told and hardly turns, so the difference is added to its command."""
        self.extra = np.clip(self.extra + (self.goal - self.mean) * .02, -.6, .6) if self.goal.any() else self.extra * .9

    def move_arms(self):
        """A script comes first, then a gesture. `weight` says how much of a joint belongs to them."""
        trust = self.weight[15]
        if self.arms and self.now - self.arms_heard < .3:
            motor = self.arms.motor
            trust = float(np.clip(motor["q"][JOINTS], 0, 1))
        elif self.arms:                 # the script is gone
            trust = max(0, trust - .03)
        if self.arms:
            motor, self.gesture, self.next = self.arms.motor[:JOINTS], None, None
            self.own = [motor[name].astype(float) for name in ("q", "dq", "tau", "kp", "kd")]
            self.own[3][12:15], self.own[4][12:15] = self.walker.kp[12:15], self.walker.kd[12:15]   # or the waist gives way
            self.weight = np.where(np.arange(JOINTS) < 12, 0, trust)
            if not trust:
                self.arms = None
            return
        if self.next and not self.gesture and (not self.next.still or not np.abs(self.goal).any()):
            self.gesture, self.next, self.begun = self.next, None, self.now
        gesture, passed = self.gesture, self.now - self.begun
        self.weight, self.own = np.zeros(JOINTS), [0, 0, 0, 60, 3]
        if gesture and passed < gesture.seconds:
            self.weight[gesture.joints] = min(1, passed / .3, (gesture.seconds - passed) / .3)
            waist = np.arange(JOINTS) < 15
            self.own = [gesture.at(passed), 0, 0, np.where(waist, self.walker.kp, 60), np.where(waist, self.walker.kd, 3)]
        else:
            self.gesture = None

    def report(self):
        robot, state = self.robot, self.state
        if self.hub.routes.get("rt/lowstate"):
            state.tick[0] = self.count * 2
            state.imu[:] = np.concatenate([robot.quat, robot.gyro, robot.acc, robot.angles])
            state.motor["q"][:JOINTS], state.motor["dq"][:JOINTS] = robot.q, robot.dq
            state.motor["tau_est"][:JOINTS] = robot.torque
            state.enabled[state.places[:JOINTS]] = 1
            self.hub.send("rt/lowstate", state.pack())
        if self.count % 10 == 0:
            for topic in ("rt/odommodestate", "rt/sportmodestate"):     # the name on the G1 and in unitree_mujoco
                if self.hub.routes.get(topic):
                    place, imu = self.place, self.place.imu_state
                    place.position, place.velocity = robot.place.tolist(), robot.speed.tolist()
                    place.body_height, place.yaw_speed = float(robot.place[2]), float(robot.data.qvel[5])
                    imu.quaternion, imu.rpy = robot.quat.tolist(), robot.angles.tolist()
                    imu.gyroscope, imu.accelerometer = robot.gyro.tolist(), robot.acc.tolist()
                    self.hub.send(topic, place.serialize())

    # Messages with motors

    def read(self, message):
        try:
            command = LowCmd(message)
        except ValueError:
            return self.note("다른 로봇용 명령이 왔어요. G1은 unitree_hg의 LowCmd_를 씁니다.")
        if not command.valid:
            return self.note("명령의 CRC가 맞지 않아 무시했어요. 보내기 전에 crc.Crc(cmd)로 채우세요.")
        return command

    def motors(self, message):
        if self.mode != SCRIPT:
            self.note("로봇이 스스로 균형을 잡는 중이라 rt/lowcmd를 무시했어요. MotionSwitcherClient의 ReleaseMode()가 먼저입니다.")
        elif command := self.read(message):
            self.command, self.heard = command, self.now

    def upper(self, message):
        if self.mode == STANDS and (command := self.read(message)):
            with self.lock:
                self.arms, self.arms_heard = command, self.now

    # Services

    def answer(self, name, action, message):
        ask = Request_.deserialize(message)
        number = ask.header.identity.api_id
        reply = Response_(ResponseHeader_(ask.header.identity, ResponseStatus_(0)), "", [])
        try:
            with self.lock:
                if number == 1:
                    reply.data = "1.0.0.0"
                else:
                    result = action(number, json.loads(ask.parameter or "{}"))
                    reply.data = "" if result is None else json.dumps(result)
        except Refused as error:
            reply.header.status.code = error.args[0]
        except (KeyError, TypeError, ValueError):
            reply.header.status.code = 3204         # RPC_ERR_SERVER_API_PARAMETER
        if not ask.header.policy.noreply:
            self.hub.send(f"rt/api/{name}/response", reply.serialize())

    def missing(self, what):
        self.note(f"{what}: 이 시뮬레이터가 아직 흉내 내지 않는 기능이에요.")
        raise Refused(3203)                         # RPC_ERR_SERVER_API_NOT_IMPL

    def upright(self, code):
        if self.mode != STANDS:
            self.note("로봇이 서 있지 않아 명령을 따르지 못했어요.")
            raise Refused(code)

    def sport(self, number, values):
        if self.mode == SCRIPT:
            self.upright(7301)                      # its service does not run while a script moves the motors
        if number in (7001, 7002, 7003, 7004, 7005):
            return {"data": [500 if self.mode == STANDS else int(self.mode == SOFT), 0, 0, 0.08,
                             round(float(self.robot.place[2]), 3)][number - 7001]}
        if number == 7101:
            wanted = values["data"]
            if wanted in (0, 1):
                self.mode = SOFT if wanted else OFF
            elif wanted in (4, 500, 501, 702, 706, 801):
                if self.mode != STANDS:
                    self.get_up()
                elif wanted == 706:
                    self.missing("쪼그려 앉기")
            else:
                self.missing("앉기" if wanted == 3 else f"FSM {wanted}")
        elif number == 7105:
            self.upright(7301)
            self.move(*values["velocity"], values.get("duration", 1.))
        elif number == 7106:
            self.upright(7301)
            if values["data"] == 3 and self.gesture:
                self.gesture.release(self.now - self.begun)
            elif values["data"] != 3:
                self.start_gesture("shake_hand" if values["data"] == 2 else "wave")
        elif number in (7103, 7104):
            self.missing("몸 높이 바꾸기" if number == 7104 else "발 높이 바꾸기")
        elif number not in (7102, 7107):            # balance and speed have only one mode here
            self.missing(f"sport {number}")

    def arm(self, number, values):
        if number == 7107:
            return [{"id": key, "name": GESTURES[name][0]} for key, name in OFFICIAL.items()]
        if number != 7106:
            self.missing(f"arm {number}")
        self.upright(7404)
        if values["data"] == 99:
            if self.gesture:
                self.gesture.release(self.now - self.begun)
        elif name := OFFICIAL.get(values["data"]):
            self.start_gesture(name)
        else:
            self.note(f"팔 동작 {values['data']}번은 이 시뮬레이터에 없어요.")
            raise Refused(7402)

    def switcher(self, number, values):
        if number == 1001:
            return {"form": "0", "name": "" if self.mode == SCRIPT else "ai"}
        if number == 1002:
            self.get_up()
        elif number == 1003 and self.mode != SCRIPT:
            if self.mode != STANDS:
                self.get_up()
            self.mode, self.command = SCRIPT, None
            self.robot.hang()
            self.note("이제 스크립트가 모터를 직접 움직입니다. 넘어지지 않게 로봇을 줄에 매달았어요.")

    def voice(self, number, values):
        if number == 1001:
            self.say(values["text"])
        elif number == 1005:
            return {"volume": self.volume}
        elif number == 1006:
            self.volume = int(values["volume"])
        elif number == 1010:
            self.light(values["R"], values["G"], values["B"])
        else:
            self.missing("소리 재생과 음성 인식")

    def light(self, *colour):
        self.robot.model.geom_rgba[self.robot.head][:3] = np.clip(colour, 0, 255) / 255 if any(colour) else self.face[:3]

    def hello(self, number, values):
        """Only here, not on a real robot. See simple.py."""
        if number == 11:
            self.home()
        elif number == 12:
            self.get_up()
        elif number == 10:
            self.upright(7404)
            return {"seconds": self.start_gesture(values["name"])}
