"""Runs a walking policy in the format of unitree_rl_lab: a folder with policy.onnx and deploy.yaml."""
from collections import deque
from pathlib import Path
import numpy as np
import onnxruntime
import yaml
from robots.language import tr

onnxruntime.disable_telemetry_events()      # the Windows edition reports to Microsoft otherwise


class Walker:
    def __init__(self, folder):
        folder = Path(folder)
        plan = yaml.safe_load((folder / "deploy.yaml").read_text(encoding="utf-8"))
        self.order = np.array(plan["joint_ids_map"], int)       # the joints of the policy in the order of the SDK
        self.rest = np.array(plan["default_joint_pos"], np.float32)
        self.kp, self.kd = np.array(plan["stiffness"], float), np.array(plan["damping"], float)
        self.period = plan["step_dt"]
        (action,), = [plan["actions"].values()]
        self.scale, self.offset = np.array(action["scale"], np.float32), np.array(action["offset"], np.float32)
        ranges = plan["commands"]["base_velocity"]["ranges"]
        self.least, self.most = np.array([ranges[k] for k in ("lin_vel_x", "lin_vel_y", "ang_vel_z")]).T
        self.terms = []
        for name, term in plan["observations"].items():
            if not hasattr(self, "see_" + name):
                raise ValueError(tr("이 정책이 쓰는 관측값 '{}'은(는) 아직 지원하지 않습니다.", name))
            self.terms.append((getattr(self, "see_" + name), np.array(term["scale"] or 1, np.float32), term["clip"],
                               term.get("params") or {}, deque(maxlen=term.get("history_length") or 1)))
        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = options.inter_op_num_threads = 1
        self.session = onnxruntime.InferenceSession((folder / "policy.onnx").read_bytes(), options, ["CPUExecutionProvider"])
        self.input = self.session.get_inputs()[0].name
        self.reset()

    def reset(self):
        self.action, self.phase = np.zeros(len(self.order), np.float32), 0.
        for *_, past in self.terms:
            past.clear()

    def see_base_ang_vel(self, **_):
        return self.gyro

    def see_projected_gravity(self, **_):
        return self.down

    def see_velocity_commands(self, **_):
        return self.command

    see_keyboard_velocity_commands = see_velocity_commands

    def see_joint_pos_rel(self, **_):
        return self.q[self.order] - self.rest

    def see_joint_vel_rel(self, **_):
        return self.dq[self.order]

    def see_last_action(self, **_):
        return self.action

    def see_gait_phase(self, period=1., **_):
        self.phase = (self.phase + self.period / period) % 1
        return np.array([np.sin(2 * np.pi * self.phase), np.cos(2 * np.pi * self.phase)])

    def step(self, q, dq, gyro, down, command):
        """The angles that the joints should have next, in the order of the SDK."""
        self.q, self.dq, self.gyro, self.down, self.command = q, dq, gyro, down, command
        seen = []
        for look, scale, clip, params, past in self.terms:
            value = np.asarray(look(**params), np.float32)
            past.append((np.clip(value, *clip) if clip else value) * scale)
            while len(past) < past.maxlen:
                past.append(past[-1])
            seen += past
        self.action = self.session.run(None, {self.input: np.concatenate(seen)[None]})[0][0]
        target = np.empty(len(self.order))
        target[self.order] = self.action * self.scale + self.offset
        return target
