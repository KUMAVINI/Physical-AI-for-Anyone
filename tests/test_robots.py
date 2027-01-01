"""runtime\\python.exe -m unittest discover tests

Uses a port of its own, so a simulator that is running meanwhile is not disturbed. Nothing leaves this PC here either:
127.0.0.2 plays the part of another computer.
"""
import ast
import asyncio
import os
import re
import shutil
import socket
import string
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
import numpy as np
os.environ["ROBOTS_LANGUAGE"] = "ko"                # the tests read what the program says
from robots import FILES, HOME, autoload, language  # noqa: E402, F401
from robots.brain import SCRIPT, SOFT, STANDS, Brain
from robots.gestures import GESTURES
from robots.learner import SCALE, Learner
from robots.link import Hub, port
from robots.maps import MAPS, find, put
from robots.message import LowCmd, LowState
from robots.robot import NAMES
from robots.texts import TEXTS
from unitree_sdk2py.idl.default import unitree_hg_msg_dds__LowCmd_
from unitree_sdk2py.idl.unitree_hg.msg.dds_ import LowState_
from unitree_sdk2py.utils import bqueue
from unitree_sdk2py.utils.crc import CRC

PYTHON = str(Path(sys.executable).with_name("python.exe"))


def free():
    with port() as sock:
        return sock.getsockname()[1]


class Alone:
    """In the place of the hub, for a robot that nobody talks to. Its time passes as fast as the PC can go."""
    routes = {}

    def __init__(self):
        self.on = {}


class Local(unittest.TestCase):
    OTHER = "127.0.0.2", 9

    def test_other_computers_are_refused(self):
        with socket.socket() as stream, socket.socket(type=socket.SOCK_DGRAM) as datagram:
            for attempt in (lambda: stream.connect(self.OTHER), lambda: stream.connect_ex(self.OTHER),
                            lambda: datagram.sendto(b"", self.OTHER), lambda: datagram.bind(("", 0)),
                            lambda: datagram.bind(("0.0.0.0", 0)), lambda: socket.create_connection(self.OTHER, .1),
                            lambda: socket.getaddrinfo("other.invalid", 80), lambda: socket.gethostbyname("other.invalid"),
                            lambda: asyncio.run(asyncio.open_connection(*self.OTHER))):
                with self.assertRaises(PermissionError):
                    attempt()

    def test_a_script_is_refused_too(self):
        code = "import urllib.request\ntry: urllib.request.urlopen('http://127.0.0.2:9')\nexcept OSError as e: print(ascii(e))"
        answer = subprocess.run([PYTHON, "-c", code], capture_output=True, text=True, env=os.environ | {"ROBOTS_LANGUAGE": "en"})
        self.assertIn("PermissionError('This program does not talk to anything outside this PC", answer.stdout + answer.stderr)

    def test_the_network_of_a_robot_is_refused(self):
        from cyclonedds.domain import Domain, DomainParticipant
        for opening in (lambda: Domain(0), DomainParticipant):
            with self.assertRaises(PermissionError):
                opening()

    def test_it_listens_only_inside_of_this_pc(self):
        hub = Hub(free())
        lines = [line.split() for line in subprocess.run(["netstat", "-ano"], capture_output=True, text=True,
                                                         errors="replace").stdout.splitlines()]
        places = [line[1] for line in lines if line and line[-1] == str(os.getpid())]
        hub.close()
        self.assertTrue(places)
        self.assertEqual([place for place in places if not place.startswith("127.0.0.1:")], [])

    def test_messages_of_other_programs_do_no_harm(self):
        hub = Hub(number := free())
        hub.start()
        with port() as sock:
            sock.settimeout(3)
            for message in (b"", b"\x16\x03\x01\xff\xff", b"=\xff\xfe\0x", b"+\xff", b"?rt/lowcmd\0"):
                sock.sendto(message, ("127.0.0.1", number))
            self.assertEqual(sock.recv(64), b"0")           # the last one is a question, and it is still answered
        hub.close()


class Messages(unittest.TestCase):
    def test_the_fast_checksum_is_the_official_one(self):
        source, official = Path(bqueue.__file__).with_name("crc.py"), {"__package__": "unitree_sdk2py.utils", "__file__": bqueue.__file__}
        exec(compile(source.read_text(encoding="utf-8"), str(source), "exec"), official)
        official, random, command = official["CRC"](), np.random.default_rng(1), unitree_hg_msg_dds__LowCmd_()
        for motor in command.motor_cmd:
            motor.mode, motor.q, motor.kp = int(random.integers(2)), float(random.normal()), float(random.uniform(0, 90))
        command.mode_machine = 5
        command.crc = CRC().Crc(command)
        self.assertEqual(command.crc, official.Crc(command))
        self.assertTrue(LowCmd(command.serialize()).valid)
        np.testing.assert_allclose(LowCmd(command.serialize()).motor["q"], [m.q for m in command.motor_cmd], rtol=1e-6)
        command.motor_cmd[3].q += 1
        self.assertFalse(LowCmd(command.serialize()).valid)
        state = LowState(5)
        state.motor["q"], state.imu[:] = random.normal(size=35), random.normal(size=13)
        message = LowState_.deserialize(state.pack())
        self.assertEqual(message.crc, official.Crc(message))
        self.assertEqual((message.mode_machine, message.imu_state.temperature), (5, 35))
        np.testing.assert_allclose([m.q for m in message.motor_state], state.motor["q"], rtol=1e-6)
        np.testing.assert_allclose(message.imu_state.rpy, state.imu[10:], rtol=1e-6)


class Languages(unittest.TestCase):
    HANGUL, HAN = re.compile("[가-힣]"), re.compile("[一-鿿]")

    def test_every_text_has_a_translation(self):
        used = set()
        for path in (HOME / "robots").rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            comments = {id(node.body[0].value) for node in ast.walk(tree) if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef))
                        and node.body and isinstance(node.body[0], ast.Expr)}
            used |= {node.value for node in ast.walk(tree) if isinstance(node, ast.Constant) and isinstance(node.value, str)
                     and path.name != "texts.py" and id(node) not in comments and self.HANGUL.search(node.value)}
        self.assertEqual(used - {language.NAMES["ko"]}, set(TEXTS))
        for korean, (english, chinese) in TEXTS.items():
            with self.subTest(korean=korean):
                self.assertFalse(self.HANGUL.search(english + chinese) or self.HAN.search(english))
                places = [sorted(form for _, place, form, _ in string.Formatter().parse(text) if place is not None)
                          for text in (korean, english, chinese)]
                self.assertEqual(places, places[:1] * 3)

    def test_the_lessons_only_differ_in_their_texts(self):
        lessons = [sorted((HOME / "lessons" / name).glob("*.py")) for name in language.NAMES]
        self.assertEqual([len(paths) for paths in lessons], [9, 9, 9])
        known = {word for text in TEXTS for word in language.every(text)}
        for paths in zip(*lessons):
            with self.subTest(name=paths[0].name):
                self.assertEqual(len({path.name for path in paths}), 1)
                codes, texts = [], []
                for path in paths:
                    tree = ast.parse(path.read_text(encoding="utf-8"))
                    for node in ast.walk(tree):
                        if isinstance(node, ast.Call) and getattr(node.func, "attr", "") in ("find", "map"):
                            self.assertIn(node.args[0].value, known)
                    texts.append([])
                    for node in [node for node in ast.walk(tree) if isinstance(node, ast.JoinedStr)]:       # words may change places
                        texts[-1].append("".join(getattr(part, "value", "") for part in node.values if isinstance(part, ast.Constant)))
                        node.values = [part for part in node.values if not isinstance(part, ast.Constant)]
                    for node in ast.walk(tree):
                        if isinstance(node, ast.Constant) and isinstance(node.value, str):
                            texts[-1].append(node.value)
                            node.value = ""
                    codes.append(ast.dump(tree))
                self.assertEqual(codes, codes[:1] * 3)
                for korean, english, chinese in zip(*texts):
                    if self.HANGUL.search(korean):
                        self.assertFalse(self.HANGUL.search(english + chinese) or self.HAN.search(english))
                    else:
                        self.assertEqual((english, chinese), (korean, korean))


class Body(unittest.TestCase):
    def setUp(self):
        self.brain = Brain(Alone())
        self.wait(1)

    def wait(self, seconds):
        for _ in range(round(seconds * 500)):
            self.brain.tick()

    def test_it_walks_as_fast_as_it_should(self):
        for wish in ((.5, 0, 0), (1, 0, 0), (-.4, 0, 0), (0, .25, 0), (0, 0, .5)):
            with self.subTest(wish=wish):
                self.brain.home()
                self.brain.move(*wish, 99)
                self.wait(4)
                data, turned = self.brain.robot.data, 0
                start = data.qpos[:2].copy()
                for _ in range(1500):
                    self.brain.tick()
                    turned += data.qvel[5] * .002
                self.assertEqual(self.brain.mode, STANDS)
                if wish[2]:
                    self.assertAlmostEqual(turned / 3, wish[2], delta=.1)
                else:
                    self.assertAlmostEqual(np.hypot(*(data.qpos[:2] - start)) / 3, np.hypot(*wish[:2]), delta=.08)

    def test_too_much_at_once_is_limited(self):
        for way in ((9, 9, 9), (9, -9, -9), (-9, 9, -9)):
            self.brain.home()
            self.brain.move(*way, 99)
            self.wait(8)
            self.assertEqual(self.brain.mode, STANDS, way)

    def test_every_gesture_keeps_the_balance(self):
        for walking in (False, True):
            for name in GESTURES:
                with self.subTest(name=name, walking=walking):
                    self.brain.home()
                    if walking:
                        self.brain.move(.5, 0, 0, 99)
                        self.wait(2)
                    self.wait(self.brain.start_gesture(name) + 3)
                    self.assertEqual((self.brain.mode, self.brain.gesture), (STANDS, None))

    def test_it_survives_a_push_and_gets_up_after_a_fall(self):
        for angle in np.arange(8) * np.pi / 4:
            self.brain.home()
            self.wait(1)
            self.brain.push(np.cos(angle), np.sin(angle), 130)
            self.wait(3)
            self.assertEqual(self.brain.mode, STANDS, np.degrees(angle))
        self.brain.push(1, 0, 900)
        self.wait(3)
        self.assertEqual(self.brain.mode, SOFT)
        self.brain.get_up()
        self.wait(2)
        self.assertEqual(self.brain.mode, STANDS)

    def test_the_rope(self):
        robot = self.brain.robot
        self.brain.switcher(1003, {})
        self.wait(3)
        self.assertEqual((self.brain.mode, robot.hanging), (SCRIPT, True))
        self.assertGreater(min(robot.data.geom_xpos[i][2] for i in robot.feet), .02)
        robot.lower()
        self.wait(2)
        self.assertFalse(robot.hanging)
        self.brain.switcher(1002, {"name": "ai"})
        self.wait(2)
        self.assertEqual(self.brain.mode, STANDS)


class Maps(unittest.TestCase):
    def setUp(self):
        self.brain = Brain(Alone())

    def wait(self, seconds):
        for _ in range(round(seconds * 500)):
            self.brain.tick()

    def test_every_start_leaves_room(self):
        for name in MAPS:
            self.brain.enter(name)
            for seed in range(4):
                with self.subTest(name=name, seed=seed):
                    self.brain.home(np.random.default_rng(seed) if seed else None)
                    self.wait(1.5)
                    self.assertEqual((self.brain.mode, self.brain.robot.touching, self.brain.reached), (STANDS, False, 0))
        for name in ("창고", "warehouse", "Warehouse", "物流仓库"):
            self.assertIs(find(name), MAPS["depot"])
        self.assertIsNone(find("바다"))

    def test_every_mission_can_be_done(self):
        for name, thing, place in (("field", "ball", (6.3, .5, .11)), ("living", "red", (4.1, 0, .24)), ("depot", None, (7.2, 0))):
            with self.subTest(name=name):
                self.brain.enter(name)
                self.wait(.5)
                if thing:
                    put(self.brain.robot, thing, *place)
                else:
                    self.brain.robot.stand(*place)
                self.wait(.5)
                self.assertTrue(self.brain.reached)
                self.assertIn(MAPS[name].praise, self.brain.speech)

    def test_xyz_returns_and_binary_export(self):
        from robots.mapping import Survey
        from robots.cloud import RAYS
        self.brain.enter("living")
        survey = Survey()
        survey.scan(self.brain)
        cloud = survey.cloud
        self.assertEqual(RAYS.shape,(11520,3))
        self.assertTrue(np.isfinite(cloud.points).all())
        self.assertLess(cloud.points[:,2].min(), .01)
        self.assertGreater(cloud.points[:,2].max(), 1.5)
        self.assertLessEqual(np.linalg.norm(cloud.points-cloud.sensor,axis=1).max(), 5.00001)
        for i in range(0,len(RAYS),91):
            d = self.brain.eyes.ray(cloud.sensor,RAYS[i])
            distance = d if d >= 0 else np.inf
            if RAYS[i,2] < 0:
                distance = min(distance, -cloud.sensor[2]/RAYS[i,2])
            if distance <= 5:
                self.assertAlmostEqual(cloud.dist[i],distance)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"points.ply"
            cloud.export(path)
            header,raw = path.read_bytes().split(b"end_header\n")
            self.assertIn(f"element vertex {len(cloud.points)}".encode(),header)
            np.testing.assert_array_equal(np.frombuffer(raw,"<f4").reshape(-1,3),cloud.points)
        survey.clear()
        self.assertEqual(len(cloud.points),0)

    def test_survey_ranges_and_resets(self):
        from robots.mapping import Survey, ANGLES, HIT, FREE, UNKNOWN
        survey = Survey()
        for name in MAPS:
            self.brain.enter(name)
            survey.scan(self.brain)
            self.assertEqual(survey.scans, 1)
            expected = self.brain.eyes.ranges(ANGLES - survey.yaw)
            actual = np.where(survey.distances < 0, 5, np.minimum(survey.distances, 5))
            np.testing.assert_allclose(actual, expected, atol=1e-8)
            self.assertTrue((survey.grid == FREE).any())
            if name == "living":
                self.assertTrue((survey.grid == HIT).any())
        survey.scan(self.brain)
        self.assertEqual(survey.scans, 2)
        self.brain.home()
        survey.scan(self.brain)
        self.assertEqual(survey.scans, 1)
        survey.clear()
        self.assertTrue((survey.grid == UNKNOWN).all())

    def test_survey_accumulates_without_seeing_through_walls(self):
        from robots.mapping import Survey, N, SIZE, FREE, HIT, UNKNOWN
        survey, mid = Survey(), SIZE//2
        survey.integrate([0,0],0,np.ones(N))
        self.assertEqual(survey.grid[mid-10,mid],HIT)
        self.assertEqual(survey.grid[mid-14,mid],UNKNOWN)
        survey.integrate([3,0],0,np.ones(N))
        self.assertEqual(survey.grid[mid,mid],FREE)
        self.assertEqual(survey.grid[mid-30,mid],FREE)
        survey.integrate([3,0],0,np.full(N,-1.))
        self.assertEqual(survey.grid[mid-10,mid],FREE)
        for point in ([15,0], [0,-15], [-60,70]):
            survey.integrate(point,0,np.full(N,-1.))
            self.assertEqual(survey.grid[mid,mid],FREE)
            self.assertEqual(survey.grid[0,0],UNKNOWN)

    def test_camera_and_laser(self):
        self.brain.enter("depot")
        self.wait(1)
        eyes = self.brain.eyes
        seen = {thing["name"]: thing for thing in eyes.see()}
        self.assertAlmostEqual(seen["박스 1"]["distance"], np.hypot(2.6, 1.25), delta=.15)
        self.assertLess(seen["박스 1"]["angle"], -15)                    # to the right
        self.assertNotIn("그린 존", seen)                                # behind the post
        self.assertAlmostEqual(eyes.ranges([0])[0], 3.95 - .26, delta=.1)

    def test_it_does_what_it_was_shown(self):
        random, folder = np.random.default_rng(0), Path(tempfile.mkdtemp())
        learner = Learner(folder / "test.npz")
        for _ in range(3):
            seen = random.uniform(-1, 1, (200, 21))
            learner.add(seen, np.sign(seen[:, [0, 1, 4]]) * SCALE)      # as if somebody only looked at these three
        learner.add(np.zeros((5, 21)), np.zeros((5, 3)))                # nobody pressed a key: nothing to learn
        learner = Learner(folder / "test.npz")
        self.assertEqual(len(learner.lessons), 3)
        learner.train()
        right = [np.sign(learner.act(moment)) == np.sign(speeds) for seen, done in learner.lessons for moment, speeds in zip(seen, done)]
        self.assertGreater(np.mean(right), .97)
        self.assertGreater(learner.progress[1], 5 * learner.progress[2])
        learner.forget()
        folder.rmdir()

    def test_demos_that_cannot_be_read_or_saved(self):
        folder = Path(tempfile.mkdtemp())
        (folder / "field.npz").write_bytes(b"PK\3\4 half a file")
        brain = Brain(Alone(), folder)
        brain.enter("field")
        self.assertEqual((brain.robot.map.name, brain.learner.path.name, brain.learner.lessons), ("field", "field.npz", []))
        self.assertIn("깨져서", brain.notes.pop())
        self.assertTrue((folder / "field.damaged").exists())
        brain.learner.path = folder / "field.damaged" / "field.npz"     # not a folder, so nothing can be saved there
        self.brain = brain
        brain.teach("show")
        brain.move(.5, 0, 0, 9)
        self.wait(.5)
        put(brain.robot, "ball", 6.3, .5, .11)
        self.wait(.5)
        self.assertEqual(len(brain.learner.lessons), 1)
        self.assertIn("저장하지 못했어요", brain.notes.pop())
        shutil.rmtree(folder)

    def test_a_fall_after_the_goal_is_not_a_failure(self):
        self.brain.enter("depot")
        self.wait(.5)
        self.brain.teach("try")
        self.brain.robot.stand(*self.brain.robot.map.focus(self.brain.robot)[0])
        self.wait(.5)
        self.brain.push(1, 0, 900)
        self.wait(1)
        self.assertEqual((self.brain.mode, self.brain.right, self.brain.tries), (SOFT, 1, 1))

    def test_a_script_takes_over_from_the_ai(self):
        self.brain.enter("depot")
        for velocity, study in (([0, 0, 0], "try"), ([0, 0, .5], "")):      # every script stops the robot at its end
            self.brain.teach("try")
            self.brain.sport(7105, {"velocity": velocity})
            self.assertEqual(self.brain.study, study)
        self.assertIn("AI 자동 실행을 멈췄어요", self.brain.notes.pop())

    def test_the_map_chosen_last_is_the_one(self):
        first = threading.Thread(target=self.brain.enter, args=("depot",))
        first.start()
        time.sleep(.05)                             # the warehouse takes much longer than that
        self.brain.light(255, 0, 0)
        self.brain.enter("studio")
        first.join()
        self.assertEqual(self.brain.robot.map.name, "studio")
        self.assertLess(self.brain.robot.model.geom_rgba[self.brain.robot.head][0], .2)      # its head is dark again

    def test_both_renderers_draw_every_map(self):
        code = "from robots import artist, maps; from robots.robot import Robot; import mujoco, os, sys; a = getattr(artist, sys.argv[1])()\n" \
               "for m in maps.MAPS.values():\n r, c = Robot(m), mujoco.MjvCamera(); c.lookat[2] = .8\n c.azimuth, c.elevation, c.distance = m.view\n" \
               " a.prepare(r.model)\n for _ in range(3): p = a.shoot(r.data, c, 320, 200)\n print(m.name, p.shape, p.mean() > 25, p.std() > 15, flush=True)\n" \
               "os._exit(0)"
        jobs = [subprocess.Popen([PYTHON, "-c", code, name], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True) for name in ("Real", "Simple")]
        for job in jobs:
            said = job.communicate(timeout=60)[0]
            self.assertEqual([said.count(f"{name} (200, 320, 3) True True") for name in MAPS], [1] * len(MAPS), said)


class Scripts(unittest.TestCase):
    """All at the same time, each with a robot of its own."""
    def play(self, path, results, seconds, keys="", act=None, enough=None):
        number = free()
        hub = Hub(number)
        brain = Brain(hub)
        hub.start()
        brain.start()
        surroundings = os.environ | {"ROBOTS_PORT": str(number), "ROBOTS_LANGUAGE": path.parent.name, "PYTHONUTF8": "1",
                                     "PYTHONUNBUFFERED": "1"}
        script = subprocess.Popen([PYTHON, "-B", str(path), "sim"], env=surroundings, stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8")
        said, seen = [], {brain.mode}
        reader = threading.Thread(target=lambda: said.extend(script.stdout), daemon=True)
        reader.start()
        script.stdin.write(keys)
        script.stdin.flush()
        end, low, high = time.monotonic() + seconds, np.full(29, 9.), np.full(29, -9.)
        while script.poll() is None and time.monotonic() < end and not (enough and enough in "".join(said)):
            time.sleep(.02)
            seen.add(brain.mode)
            joints = brain.robot.joints
            low, high = np.minimum(low, joints), np.maximum(high, joints)
            if act:
                act(brain)
        code = script.poll()
        script.kill()
        script.wait()
        reader.join(2)
        script.stdin.close()
        script.stdout.close()
        brain.closing = True
        brain.join(1)
        hub.close()
        moved = dict(zip(NAMES, np.degrees(high - low)))
        results[path.stem] = code, "".join(said), seen, moved, brain.robot.data.qpos[:3].copy(), hub.traffic, brain.bumps

    def test_lessons_and_examples(self):
        def push(brain):
            if brain.speech and brain.now > brain.shoved + 3:       # like a person: once it asks for it, and then again
                brain.push(1, 0, 130)

        began, walked, folder = [], [], Path(tempfile.mkdtemp())

        def pause(brain):       # while the script looks for the robot, and again in the middle of its way
            now = time.monotonic()
            began.append(now)
            if brain.robot.data.qpos[0] > .2:
                walked.append(now)
            brain.paused = now - began[0] < 7 or bool(walked) and now - walked[0] < 13

        (folder / "ko").mkdir()
        (folder / "ko" / "pause.py").write_text("from robots import G1\nrobot = G1()\nrobot.walk(1)\n", encoding="utf-8")
        results, official = {}, FILES / "official"
        jobs = [dict(path=HOME / "lessons" / f"{name}.py", seconds=55) for name in (
            "en/1_hello", "ko/2_walk", "zh/4_dance", "ko/5_official_sdk", "en/6_motors", "zh/7_soccer", "en/8_depot")]
        jobs += [dict(path=folder / "ko" / "pause.py", seconds=55, act=pause),
                 dict(path=HOME / "lessons/ko/3_feel.py", seconds=20, act=push, enough="기울었습니다"),
                 dict(path=official / "g1_low_level_example.py", seconds=13, keys="\n"),
                 dict(path=official / "g1_arm7_sdk_dds_example.py", seconds=30, keys="\n")]
        threads = [threading.Thread(target=self.play, kwargs=job | {"results": results}) for job in jobs]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        shutil.rmtree(folder)
        self.assertEqual(len(results), len(jobs))
        self.assertAlmostEqual(results["pause"][4][0], 1, delta=.15)
        self.assertEqual(results["pause"][0], 0, results["pause"][1])
        for name, (code, said, seen, moved, place, traffic, bumps) in results.items():
            with self.subTest(name=name):
                self.assertNotIn("Traceback", said)
                self.assertGreater(place[2], .7, "it has fallen")
                if name[0].isdigit() and name != "3_feel":
                    self.assertEqual(code, 0, said)
        self.assertGreater(results["1_hello"][3]["right_shoulder_roll"], 50)
        self.assertLess(np.hypot(*results["2_walk"][4][:2]), .12)
        self.assertIn("기울었습니다", results["3_feel"][1])
        self.assertGreater(results["4_dance"][3]["waist_yaw"], 40)
        self.assertGreater(results["5_official_sdk"][4][0], .8)     # 1.8 on its own, but ten robots at once are slower than the clock
        self.assertEqual(results["8_depot"][6], 0)
        self.assertGreater(results["6_motors"][5]["rt/lowcmd"], 5500)
        self.assertGreater(results["6_motors"][3]["left_knee"], 30)
        self.assertGreater(results["g1_low_level_example"][3]["left_ankle_pitch"], 50)
        self.assertGreater(results["g1_arm7_sdk_dds_example"][3]["left_shoulder_roll"], 60)


class Screen(unittest.TestCase):
    def test_the_window(self):
        from PySide6.QtCore import QEvent, Qt
        from PySide6.QtGui import QKeyEvent, QMouseEvent, QTextCursor
        from PySide6.QtWidgets import QApplication
        from robots import window
        from robots.artist import Choice
        app, choice, folder = QApplication([]), Choice(), Path(tempfile.mkdtemp())
        window.PORT, window.Scripts.MINE, language.FILE = free(), folder / "my", folder / "language.txt"
        hub = Hub(window.PORT)
        brain = Brain(hub, folder)
        hub.start()
        brain.start()
        screen = window.Window(brain, choice)
        screen.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        screen.show()
        scripts, view = screen.scripts, screen.view

        def wait(until, seconds=20):
            end = time.monotonic() + seconds
            while not until() and time.monotonic() < end:
                app.processEvents()
                time.sleep(.01)
            self.assertTrue(until())

        def click(point):
            spot = view.spot(point)
            for kind in (QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonRelease):
                app.sendEvent(view, QMouseEvent(kind, spot, view.mapToGlobal(spot), Qt.MouseButton.LeftButton,
                                                Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier))

        titles = [scripts.choice.itemText(i) for i in range(scripts.choice.count())]
        self.assertEqual([title[:2] for title in titles if title[1:2] == "."], [f"{i}." for i in range(1, 10)])
        self.assertEqual(sum(title.startswith("공식 예제") for title in titles), 5)
        self.assertEqual(scripts.choice.currentText(), "1. 인사하기")
        screen.pages.button(3).click()
        self.assertTrue(screen.survey.active)
        self.assertGreater(screen.survey.scans, 0)
        self.assertTrue(screen.mapping.orbit.isVisible())
        screen.mapping.orbit.zoom(.8)
        wait(lambda: abs(screen.mapping.orbit.span-8.4)<.01)
        screen.mapping.mode[0].click()
        self.assertTrue(screen.mapping.plot.isVisible())
        screen.mapping.zoom(-4)
        self.assertEqual(screen.mapping.plot.span, 8)
        screen.mapping.toggle.click()
        self.assertFalse(screen.survey.active)
        self.assertTrue(screen.mapping.plot.export(str(folder / "map.png")))
        self.assertEqual(window.QImage(str(folder / "map.png")).width(), 1200)
        screen.mapping.erase()
        self.assertEqual(screen.survey.scans, 0)
        screen.select_page(2)
        self.assertTrue(view.laser)
        screen.panel_button.click()
        self.assertTrue(screen.side.isHidden())
        self.assertFalse(view.laser)
        screen.select_page(1)
        self.assertFalse(screen.side.isHidden())
        self.assertTrue(screen.pause.isVisible())
        screen.pause.click()
        self.assertTrue(brain.paused)
        self.assertIn("재생", screen.pause.text())
        screen.pause.click()
        self.assertFalse(brain.paused)
        screen.theme_file = folder / "theme.txt"
        previous = screen.dark
        screen.theme.click()
        self.assertNotEqual(screen.dark,previous)
        self.assertEqual(screen.theme_file.read_text(),"dark" if screen.dark else "light")
        screen.theme.click()
        scripts.fold.click()
        wait(scripts.out.isHidden)
        scripts.fold.click()
        wait(lambda: scripts.out.isVisible() and scripts.out.maximumHeight()>10000)
        screen.select_page(0)
        brain.paused = True
        view.reset_camera()
        first = view.frame(320, 240)
        self.assertIs(view.frame(320, 240), first)
        view.camera.azimuth += 15
        self.assertIsNot(view.frame(320, 240), first)
        view.reset_camera()
        brain.paused = False
        view.frame(320, 240)
        self.assertIsNone(view.cached_frame)
        scripts.open_search()
        scripts.search.setText("robot.wave")
        scripts.find_next()
        self.assertEqual(scripts.editor.textCursor().selectedText(), "robot.wave")
        scripts.hide_search()
        scripts.editor.insertPlainText("robot.wave")
        scripts.editor.insertPlainText("  ")
        draft = scripts.editor.toPlainText()
        scripts.reload()
        self.assertEqual(scripts.editor.toPlainText(), draft)
        scripts.save_now()
        self.assertFalse(scripts.editor.document().isModified())
        self.assertEqual(scripts.file.read_text(encoding="utf-8"), draft)
        scripts.reset.click()
        scripts.editor.setPlainText("from robots import G1\nrobot = G1()\nrobot.wlak(1)\n")
        scripts.toggle()
        wait(lambda: "3번째 줄" in scripts.out.toPlainText())
        self.assertEqual(scripts.editor.textCursor().blockNumber(), 2)
        copy = folder / "my" / "ko" / "1_hello.py"
        self.assertTrue(copy.exists() and scripts.reset.isEnabled())
        scripts.reset.click()                       # the lesson is back, and the copy is gone
        self.assertIn("robot.wave()", scripts.editor.toPlainText())
        self.assertFalse(copy.exists())
        editor, text = scripts.editor, "if on:\nwalk()\n\nturn()\nstop()"
        editor.setPlainText(text)
        cursor = editor.textCursor()
        cursor.setPosition(text.index("walk"))
        cursor.setPosition(text.index("stop"), QTextCursor.MoveMode.KeepAnchor)     # up to the beginning of the last line
        editor.setTextCursor(cursor)
        for key, wanted in ((Qt.Key.Key_Tab, "if on:\n    walk()\n\n    turn()\nstop()"), (Qt.Key.Key_Backtab, text)):
            app.sendEvent(editor, QKeyEvent(QEvent.Type.KeyPress, key, Qt.KeyboardModifier.NoModifier))
            self.assertEqual(editor.toPlainText(), wanted)
        scripts.reset.click()

        def script(name, text):
            path = folder / "my" / name
            path.parent.mkdir(exist_ok=True)
            path.write_text(text, encoding="utf-8")
            scripts.load(path)
            return path

        hello, stopped = HOME / "lessons/ko/1_hello.py", scripts.process.ProcessState.NotRunning
        script("loop.py", "while True:\n    print('가나다')\n")        # it prints much faster than anything could be shown
        scripts.toggle()
        wait(lambda: "가나다" in scripts.out.toPlainText())
        gaps, last = [], time.monotonic()
        while sum(gaps) < 3:
            app.processEvents()
            gaps.append(time.monotonic() - last)
            last += gaps[-1]
        self.assertLess(max(gaps), 1)
        scripts.toggle()
        wait(lambda: scripts.process.state() == stopped, 3)
        script("late.py", "import time\ntime.sleep(1)\n1 / 0\n")
        scripts.toggle()
        scripts.load(hello)                         # meanwhile somebody reads a lesson, where nothing is wrong
        wait(lambda: "3번째 줄" in scripts.out.toPlainText())
        self.assertEqual(editor.extraSelections(), [])
        gone = script("gone.py", "print(1)\n")
        scripts.load(hello)
        gone.unlink()
        scripts.load(gone)
        self.assertEqual((scripts.path, scripts.choice.findData(str(gone)), gone.exists()), (hello, -1, False))
        script("gone.py", "print(1)\n").unlink()
        scripts.load(hello)
        self.assertFalse(gone.exists())
        (folder / "file").write_text("")
        window.Scripts.MINE = folder / "file" / "my"        # nothing can be saved there
        editor.setPlainText("print('changed')\n1 / 0\n")
        scripts.toggle()
        wait(lambda: "2번째 줄" in scripts.out.toPlainText())
        scripts.load(HOME / "lessons/ko/2_walk.py")
        scripts.load(hello)
        self.assertIn("changed", editor.toPlainText())
        scripts.reset.click()
        self.assertFalse(scripts.unsaved)
        window.Scripts.MINE = folder / "my"
        for name, title, tab, state in (("en", "1. Say hello", "Control", "Standing"), ("zh", "1. 打招呼", "操控", "站立"),
                                        ("ko", "1. 인사하기", "조종", "서 있음")):
            with self.subTest(language=name):
                screen.speak(name)
                wait(lambda: view.state()[1] == state)
                self.assertEqual((screen.scripts.choice.currentText(), screen.tabs.tabText(0)), (title, tab))
                self.assertEqual(language.FILE.read_text(), name)
                self.assertLess(screen.minimumSizeHint().height(), 600)         # for a laptop with 1280 x 720
        scripts = screen.scripts
        view.held.append(window.AHEAD)
        wait(lambda: "걷는 중" in view.state()[1])
        view.held.clear()
        brain.push(1, 0, 900)
        wait(view.help.isVisible)
        view.help.click()
        self.assertEqual(brain.mode, STANDS)
        screen.tabs.setCurrentIndex(2)
        scripts.load(HOME / "lessons/ko/9_living.py")           # needs the picture of the head camera
        scripts.toggle()
        wait(lambda: brain.robot.map.name == "living" and brain.reached, 45)
        self.assertEqual(brain.speech, "미션 클리어!")
        self.assertTrue(screen.lab.does.text().startswith("행동: "))
        self.assertGreater(screen.lab.sight.height(), 300)
        camera = screen.lab.sight.grab().toImage()
        colour = camera.pixelColor(camera.width() // 2, camera.height() - 5)
        self.assertGreater(colour.red() + colour.green() + colour.blue(), 120)      # the floor in front of the robot
        wait(lambda: "끝" in scripts.out.toPlainText())         # otherwise it would start again
        brain.home()
        robot, box = brain.robot, brain.robot.data.body("red").xpos
        wait(lambda: abs(view.camera.lookat[:2]).max() < .02)
        start = box.copy()
        click(box + (0, -.12, .2))                  # the camera stands outside of the room, but the wall is not in the way
        wait(lambda: np.hypot(*(box - start)[:2]) > .04, 3)
        click(robot.data.xpos[robot.torso] + (0, 0, .1))
        self.assertEqual(brain.shove[0], robot.torso)
        screen.close()
        brain.closing = True
        brain.join(1)
        hub.close()
        shutil.rmtree(folder)


if __name__ == "__main__":
    unittest.main()
