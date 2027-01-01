"""The computer inside of the robot: it keeps the balance, walks, moves the arms, learns and answers the scripts."""
import json
import threading
import time
from collections import deque
from contextlib import nullcontext
from functools import partial
import mujoco
import numpy as np
from unitree_sdk2py.idl.default import unitree_go_msg_dds__SportModeState_
from unitree_sdk2py.idl.unitree_api.msg.dds_ import Request_, Response_, ResponseHeader_, ResponseStatus_
from robots import FILES, HOME
from robots.eyes import Eyes
from robots.gestures import GESTURES, OFFICIAL, Gesture
from robots.language import tr
from robots.learner import Learner, notice
from robots.maps import find
from robots.message import LowCmd, LowState
from robots.robot import JOINTS, STAND, STEP, Robot
from robots.walker import Walker

LEAST, MOST = np.array([-.5, -.3, -.6]), np.array([1., .3, .6])     # tested speeds: ahead, left (m/s), turn (rad/s)
TOGETHER = 1.7          # how much of these speeds at the same time, all of them would be 3
FASTER = np.array([1.5, 1., 2.5]) * .02     # how much they may change within one step of the policy
STANDS, SOFT, OFF, SCRIPT = "stands", "soft", "off", "script"       # who moves the motors: the policy, nobody, a script


class Refused(Exception):
    """With the number that the robot answers."""


class Brain(threading.Thread):
    def __init__(self, hub, folder=HOME / "my"):
        super().__init__(daemon=True, name="robot")
        self.robot, self.walker, self.hub = None, Walker(FILES / "walk"), hub
        self.lock, self.notes = threading.RLock(), deque(maxlen=50)
        self.count, self.now, self.paused, self.closing = 0, 0., False, False
        self.state, self.place = LowState(5), unitree_go_msg_dds__SportModeState_()     # 5: the G1 with 29 joints
        self.speech, self.spoken, self.volume = "", 0., 80
        self.folder, self.learners, self.random = folder, {}, np.random.default_rng()       # demonstrations of each map
        self.scene_id = 0
        self.enter("studio")
        services = {"sport": self.sport, "arm": self.arm, "motion_switcher": self.switcher, "voice": self.voice,
                    "simulator": self.simulator}
        hub.on |= {f"rt/api/{name}/request": partial(self.answer, name, action) for name, action in services.items()}
        hub.on |= {"rt/lowcmd": self.motors, "rt/arm_sdk": self.upper}

    # What the window and the scripts can ask for

    def enter(self, name):
        """To another map. The model is made anew for it, which takes a moment."""
        place = find(name)
        if not place:
            raise ValueError(name)
        self.going = ticket = object()
        robot = self.robot if self.robot and self.robot.map is place else Robot(place)
        with self.lock:
            if self.going is not ticket:            # meanwhile somebody has chosen yet another map
                return
            if robot is not self.robot:
                self.face = robot.model.geom_rgba[robot.head].copy()
            self.robot, self.eyes, self.ghost = robot, Eyes(robot), mujoco.MjData(robot.model)
            self.light()
            if place.name not in self.learners:
                learner = self.learners[place.name] = Learner(self.folder / f"{place.name}.npz")
                if learner.damaged:
                    self.note(tr("저장된 데모 파일이 깨져서 읽지 못했어요. 이 맵의 데모는 새로 녹화해야 합니다."))
            self.learner = self.learners[place.name]
            self.teach()
            self.home()

    def home(self, random=None):
        """The robot and all things back to the beginning, or somewhere else with `random`."""
        with self.lock:
            self.scene_id += 1
            self.robot.start(random)
            self.reached, self.began, self.bumps, self.touched, self.record = 0., self.now, 0, False, ([], [])
            self.get_up()

    def get_up(self):
        """Upright again on the spot. That is a shortcut of the simulation: the policy cannot get up from the floor."""
        with self.lock:
            robot, yaw = self.robot, self.robot.angles[2]
            x, y = robot.data.qpos[:2]
            for reach in (0, .3, .5, .8, 1.2):          # as close as possible, but not inside of a thing
                for way in np.arange(8) * np.pi / 4:
                    robot.stand(x + reach * np.cos(way), y + reach * np.sin(way), yaw)
                    if not robot.touching:
                        break
                if not robot.touching:
                    break
            self.shove, self.shoved, self.fell = (robot.torso, np.zeros(3)), 0., 0.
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

    def push(self, x, y, newtons=90., seconds=.12, body=None):
        """The robot, or another body."""
        with self.lock:
            self.robot.data.xfrc_applied[:] = 0
            force = np.array([x, y, 0]) / (np.hypot(x, y) or 1) * newtons
            self.shove, self.shoved = (body or self.robot.torso, force), self.now + seconds

    def say(self, text):
        self.speech, self.spoken = text, self.now + 1.5 + .09 * len(text)

    def note(self, text):
        """For the person in front of the screen. The same thing is not repeated."""
        if not self.notes or self.notes[-1] != text:
            self.notes.append(text)

    # Tasks and learning, see maps.py and learner.py

    def teach(self, how=""):
        """`show`: remember what a person does. `try`: let the network walk. Both start elsewhere again and again."""
        with self.lock:
            self.study, self.tries, self.right = how, 0, 0
            if how:
                self.home(self.random)

    def task(self):
        """10 times a second: is it done, and what does the person or the network do?"""
        robot = self.robot
        if not robot.map.task:
            return
        before, self.touched = self.touched, robot.touching
        self.bumps += self.touched and not before
        if not self.reached and robot.map.done(robot):
            self.reached = self.now
            self.say(tr(robot.map.praise) + (tr(" {}번 부딪혔어요.", self.bumps) if robot.map.gentle and self.bumps else ""))
            if self.study == "show":
                try:
                    self.learner.add(*self.record)
                except OSError:         # a full disk, or a folder where nothing can be saved
                    self.note(tr("데모를 파일로 저장하지 못했어요. 지금은 쓸 수 있지만 프로그램을 끄면 사라집니다."))
            elif self.study:
                self.tries, self.right = self.tries + 1, self.right + 1
        if not self.study:
            return
        if self.reached:
            if self.now - self.reached > 1.5:
                self.home(self.random)
        elif self.study == "show":
            self.record[0].append(notice(robot, self.eyes))
            self.record[1].append(self.wish if self.now < self.until else np.zeros(3))
        elif self.now - self.began > 45:
            self.tries += 1
            self.note(tr("45초 안에 못 해서 새 위치에서 다시 시작합니다."))
            self.home(self.random)
        elif self.learner.layers:
            self.move(*self.learner.act(notice(robot, self.eyes)), .3)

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
                self.mode, self.fell = SOFT, self.now
                self.tries += self.study == "try" and not self.reached
                self.note(tr("넘어졌어요. 새 위치에서 다시 시작합니다." if self.study else "넘어졌어요! '일으켜 세우기'를 누르세요."))
            else:
                if self.count % 50 == 0:
                    self.task()
                self.think()
        elif self.study and self.mode == SOFT and self.now - self.fell > 1.5:
            self.home(self.random)
        if self.mode == STANDS:
            robot.drive(*self.plan)
        elif self.mode == SCRIPT and self.command and self.now - self.heard < .2:
            on, motor = self.command.enabled[:JOINTS], self.command.motor[:JOINTS]
            robot.drive(motor["q"], motor["dq"], motor["tau"] * on, motor["kp"] * on, motor["kd"] * on)
        else:
            robot.drive(0, 0, 0, 0, 0 if self.mode == OFF else 3)
        body, force = self.shove
        robot.data.xfrc_applied[body][:3] = force if self.now < self.shoved else 0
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
        q, dq, down, weight = robot.joints.copy(), robot.rates.copy(), robot.down, self.weight
        if weight.any():
            q += weight * (self.target - q)
            dq *= 1 - weight
            self.ghost.qpos[:7], self.ghost.qpos[7:7 + JOINTS] = data.qpos[:7], q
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
            return self.note(tr("다른 로봇용 명령이 왔어요. G1은 unitree_hg의 LowCmd_를 씁니다."))
        if not command.valid:
            return self.note(tr("명령의 CRC가 맞지 않아 무시했어요. 보내기 전에 crc.Crc(cmd)로 채우세요."))
        return command

    def motors(self, message):
        if self.mode != SCRIPT:
            self.note(tr("로봇이 스스로 균형을 잡는 중이라 rt/lowcmd를 무시했어요. MotionSwitcherClient의 ReleaseMode()가 먼저입니다."))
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
        slow = (name, number) == ("simulator", 20)      # another map takes a moment, and the window should not stand still
        try:
            with nullcontext() if slow else self.lock:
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
        self.note(tr("{}: 이 시뮬레이터가 아직 흉내 내지 않는 기능이에요.", tr(what)))
        raise Refused(3203)                         # RPC_ERR_SERVER_API_NOT_IMPL

    def upright(self, code):
        if self.mode != STANDS:
            self.note(tr("로봇이 서 있지 않아 명령을 따르지 못했어요."))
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
            if self.study == "try" and any(values["velocity"]):         # only one of them can lead the robot
                self.teach()
                self.note(tr("스크립트가 로봇을 움직여서 AI 자동 실행을 멈췄어요."))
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
            return [{"id": key, "name": tr(GESTURES[name][0])} for key, name in OFFICIAL.items()]
        if number != 7106:
            self.missing(f"arm {number}")
        self.upright(7404)
        if values["data"] == 99:
            if self.gesture:
                self.gesture.release(self.now - self.begun)
        elif name := OFFICIAL.get(values["data"]):
            self.start_gesture(name)
        else:
            self.note(tr("팔 동작 {}번은 이 시뮬레이터에 없어요.", values["data"]))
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
            self.note(tr("이제 스크립트가 모터를 직접 움직입니다. 넘어지지 않게 로봇을 줄에 매달았어요."))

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

    def simulator(self, number, values):
        """Only here, not on a real robot. See simple.py."""
        if number == 11:
            self.home()
        elif number == 12:
            self.get_up()
        elif number == 10:
            self.upright(7404)
            return {"seconds": self.start_gesture(values["name"])}
        elif number == 20:
            self.enter(values["name"])
        elif number == 21:
            return self.eyes.see()
        elif number == 22:
            return self.eyes.ranges(np.radians(values["angles"])).round(3).tolist()
        elif number == 23:
            return {"done": bool(self.reached), "target": self.robot.map.focus(self.robot)[1].tolist()}
