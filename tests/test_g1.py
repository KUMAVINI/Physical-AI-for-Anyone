"""runtime\\python.exe -m unittest discover tests

Uses a port of its own, so a simulator that is running meanwhile is not disturbed. Nothing leaves this PC here either:
127.0.0.2 plays the part of another computer.
"""
import asyncio
import os
import socket
import subprocess
import sys
import threading
import time
import unittest
from pathlib import Path
import numpy as np
from g1 import FILES, HOME, autoload            # noqa: F401
from g1.brain import SCRIPT, SOFT, STANDS, Brain
from g1.gestures import GESTURES
from g1.link import Hub, port
from g1.message import LowCmd, LowState
from g1.robot import NAMES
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
        answer = subprocess.run([PYTHON, "-c", code], capture_output=True, text=True)
        self.assertIn("PermissionError", answer.stdout + answer.stderr)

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


class Scripts(unittest.TestCase):
    """All at the same time, each with a robot of its own."""
    def play(self, path, results, seconds, keys="", act=None, enough=None):
        number = free()
        hub = Hub(number)
        brain = Brain(hub)
        hub.start()
        brain.start()
        surroundings = os.environ | {"HELLO_G1_PORT": str(number), "PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1"}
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
            joints = brain.robot.data.qpos[7:]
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
        results[path.stem] = code, "".join(said), seen, moved, brain.robot.data.qpos[:3].copy(), hub.traffic

    def test_lessons_and_examples(self):
        def push(brain):
            if brain.now > 4 and not brain.shoved:
                brain.push(1, 0, 130)

        results, official = {}, FILES / "official"
        jobs = [dict(path=HOME / "lessons" / f"{name}.py", seconds=55) for name in (
            "1_hello", "2_walk", "4_dance", "5_official_sdk", "6_motors")]
        jobs += [dict(path=HOME / "lessons" / "3_feel.py", seconds=20, act=push, enough="기울었습니다"),
                 dict(path=official / "g1_low_level_example.py", seconds=13, keys="\n"),
                 dict(path=official / "g1_arm7_sdk_dds_example.py", seconds=30, keys="\n")]
        threads = [threading.Thread(target=self.play, kwargs=job | {"results": results}) for job in jobs]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(len(results), len(jobs))
        for name, (code, said, seen, moved, place, traffic) in results.items():
            with self.subTest(name=name):
                self.assertNotIn("Traceback", said)
                self.assertGreater(place[2], .7, "it has fallen")
                if name[0].isdigit() and name != "3_feel":
                    self.assertEqual(code, 0, said)
        self.assertGreater(results["1_hello"][3]["right_shoulder_roll"], 50)
        self.assertLess(np.hypot(*results["2_walk"][4][:2]), .12)
        self.assertIn("기울었습니다", results["3_feel"][1])
        self.assertGreater(results["4_dance"][3]["waist_yaw"], 40)
        self.assertGreater(results["5_official_sdk"][4][0], 1.2)
        self.assertGreater(results["6_motors"][5]["rt/lowcmd"], 5500)
        self.assertGreater(results["6_motors"][3]["left_knee"], 30)
        self.assertGreater(results["g1_low_level_example"][3]["left_ankle_pitch"], 50)
        self.assertGreater(results["g1_arm7_sdk_dds_example"][3]["left_shoulder_roll"], 60)


class Screen(unittest.TestCase):
    def test_a_mistake_is_marked_in_the_editor(self):
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QApplication
        from g1 import window
        app = QApplication([])
        window.PORT = free()
        hub = Hub(window.PORT)
        brain = Brain(hub)
        hub.start()
        brain.start()
        screen = window.Window(brain)
        screen.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        screen.show()
        scripts = screen.scripts
        scripts.MINE = Path(os.environ["TEMP"]) / f"hello-g1-test-{os.getpid()}"

        def wait(until):
            end = time.monotonic() + 20
            while not until() and time.monotonic() < end:
                app.processEvents()
                time.sleep(.01)
            self.assertTrue(until())

        titles = [scripts.choice.itemText(i) for i in range(scripts.choice.count())]
        self.assertEqual(sum(title[:2] in ("1.", "2.", "3.", "4.", "5.", "6.") for title in titles), 6)
        self.assertEqual(sum(title.startswith("공식 예제") for title in titles), 5)
        self.assertEqual(scripts.choice.currentText(), "1. 인사하기")
        scripts.editor.setPlainText("from g1 import G1\nrobot = G1()\nrobot.wlak(1)\n")
        scripts.toggle()
        wait(lambda: "3번째 줄" in scripts.out.toPlainText())
        self.assertEqual(scripts.editor.textCursor().blockNumber(), 2)
        self.assertTrue(scripts.reset.isEnabled())
        scripts.reset.click()                       # the lesson is back, and the copy is gone
        self.assertIn("robot.wave()", scripts.editor.toPlainText())
        self.assertEqual(list(scripts.MINE.iterdir()), [])
        scripts.MINE.rmdir()
        screen.view.held.append(window.AHEAD)
        wait(lambda: "걷는 중" in screen.view.state()[1])
        screen.view.held.clear()
        brain.push(1, 0, 900)
        wait(lambda: screen.view.help.isVisible())
        screen.view.help.click()
        self.assertEqual(brain.mode, STANDS)
        screen.close()
        brain.closing = True
        brain.join(1)
        hub.close()


if __name__ == "__main__":
    unittest.main()
