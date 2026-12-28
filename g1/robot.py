"""The body: the official MuJoCo model of the G1 with 29 joints, its motors and its sensors."""
import mujoco
import numpy as np
from g1 import FILES

JOINTS = 29
LEG = "hip_pitch hip_roll hip_yaw knee ankle_pitch ankle_roll".split()
ARM = "shoulder_pitch shoulder_roll shoulder_yaw elbow wrist_roll wrist_pitch wrist_yaw".split()
NAMES = [f"{side}_{joint}" for side in ("left", "right") for joint in LEG] + ["waist_yaw", "waist_roll", "waist_pitch"]
NAMES += [f"{side}_{joint}" for side in ("left", "right") for joint in ARM]        # in the order of the SDK
STEP = .002             # seconds; the motors and the messages of the G1 run with 500 Hz as well
HANG = .07              # metres below the feet while the robot hangs on the rope
# Standing with bent knees, in the order of the SDK: two legs, waist, two arms
STAND = np.array([-.1, 0, 0, .3, -.2, 0] * 2 + [0, 0, 0] + [0, .25, 0, .97, .15, 0, 0] + [0, -.25, 0, .97, -.15, 0, 0])


def scene():
    """The model of Unitree on a floor with some light."""
    # Read here, because MuJoCo itself does not find files in a folder with Korean letters.
    meshes = {path.name: path.read_bytes() for path in (FILES / "g1" / "meshes").iterdir()}
    spec = mujoco.MjSpec.from_string((FILES / "g1" / "g1_29dof.xml").read_text(encoding="utf-8"), assets=meshes)
    spec.option.timestep = STEP
    spec.stat.center, spec.stat.extent = [0, 0, .7], 2
    spec.visual.headlight.ambient, spec.visual.headlight.diffuse = [.35] * 3, [.45] * 3
    spec.visual.headlight.specular = [.1] * 3
    spec.visual.quality.shadowsize, spec.visual.quality.offsamples = 4096, 4
    spec.visual.map.znear, spec.visual.map.zfar = .02, 40
    spec.visual.global_.offwidth, spec.visual.global_.offheight = 1920, 1200
    spec.visual.rgba.haze = [.13, .15, .19, 1]
    kind = mujoco.mjtTexture
    spec.add_texture(name="sky", type=kind.mjTEXTURE_SKYBOX, builtin=mujoco.mjtBuiltin.mjBUILTIN_GRADIENT,
                     rgb1=[.27, .31, .39], rgb2=[.10, .11, .14], width=256, height=1536)
    spec.add_texture(name="floor", type=kind.mjTEXTURE_2D, builtin=mujoco.mjtBuiltin.mjBUILTIN_CHECKER,
                     mark=mujoco.mjtMark.mjMARK_EDGE, rgb1=[.20, .22, .27], rgb2=[.17, .19, .235],
                     markrgb=[.33, .36, .43], width=300, height=300)
    floor = spec.add_material(name="floor", texrepeat=[1, 1], texuniform=True, reflectance=.08)
    floor.textures[mujoco.mjtTextureRole.mjTEXROLE_RGB] = "floor"
    spec.worldbody.add_geom(name="floor", type=mujoco.mjtGeom.mjGEOM_PLANE, size=[0, 0, .05], material="floor")
    # It comes along with the robot, as there are no clean shadows far away from a light.
    spec.body("pelvis").add_light(pos=[1.5, 1.5, 3.2], dir=[-.35, -.35, -1], mode=mujoco.mjtCamLight.mjCAMLIGHT_TRACK,
                                  type=mujoco.mjtLightType.mjLIGHT_DIRECTIONAL, diffuse=[.55] * 3, specular=[.2] * 3,
                                  castshadow=True)
    # A rope like in a laboratory: the hook can be moved freely and holds the upper body as soon as the weld is active.
    hook = spec.worldbody.add_body(name="hook", mocap=True)
    hook.add_geom(name="rope", type=mujoco.mjtGeom.mjGEOM_CAPSULE, fromto=[0, 0, .4, 0, 0, 5], size=[.006, 0, 0],
                  rgba=[.95, .75, .3, 0], contype=0, conaffinity=0)
    weld = spec.add_equality(name="hook", type=mujoco.mjtEq.mjEQ_WELD, objtype=mujoco.mjtObj.mjOBJ_BODY,
                             name1="hook", name2="torso_link", active=False)
    weld.data = [0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 1]
    return spec.compile()


class Robot:
    def __init__(self):
        self.model = scene()
        self.data = mujoco.MjData(self.model)
        self.torso, self.rope = self.model.body("torso_link").id, self.model.geom("rope").id
        head = self.model.mesh("head_link").id
        self.head = next(i for i in range(self.model.ngeom) if self.model.geom_dataid[i] == head)
        self.feet = [i for i in range(self.model.ngeom) if self.model.geom_type[i] == mujoco.mjtGeom.mjGEOM_SPHERE
                     and "ankle_roll" in self.model.body(self.model.geom_bodyid[i]).name]
        where = {self.model.sensor(i).name: slice(adr := self.model.sensor_adr[i], adr + self.model.sensor_dim[i])
                 for i in range(self.model.nsensor)}
        sensors = self.data.sensordata
        self.q, self.dq, self.torque = (sensors[k * JOINTS:(k + 1) * JOINTS] for k in range(3))
        self.quat, self.gyro, self.acc = (sensors[where["imu_" + name]] for name in ("quat", "gyro", "acc"))
        self.place, self.speed = sensors[where["frame_pos"]], sensors[where["frame_vel"]]
        self.limit = self.model.jnt_actfrcrange[1:, 1].copy()       # of every motor in Nm
        self.stand()

    def stand(self, x=0., y=0., yaw=0.):
        """Put it on its feet at this place."""
        data = self.data
        mujoco.mj_resetData(self.model, data)
        data.qpos[:2], data.qpos[3:7], data.qpos[7:] = (x, y), (np.cos(yaw / 2), 0, 0, np.sin(yaw / 2)), STAND
        self.model.geom_rgba[self.rope, 3] = 0
        mujoco.mj_kinematics(self.model, data)
        data.qpos[2] -= min(data.geom_xpos[i][2] - self.model.geom_size[i][0] for i in self.feet)
        mujoco.mj_forward(self.model, data)

    def hang(self):
        """On the rope, so that it cannot fall while a script moves every single motor."""
        data, yaw = self.data, self.angles[2]
        data.mocap_pos[0], data.mocap_quat[0] = data.xpos[self.torso], (np.cos(yaw / 2), 0, 0, np.sin(yaw / 2))
        self.floor = data.xpos[self.torso][2]
        self.height = self.floor + HANG
        data.eq_active[0] = self.model.geom_rgba[self.rope, 3] = 1

    def lower(self):
        """Down to the floor. The rope comes off there."""
        self.height = self.floor - .01

    @property
    def hanging(self):
        return bool(self.data.eq_active[0])

    def drive(self, q, dq, tau, kp, kd):
        """What the boards of the motors do: a spring and a damper around the target."""
        self.data.ctrl[:] = np.clip(tau + kp * (q - self.data.qpos[7:]) + kd * (dq - self.data.qvel[6:]),
                                    -self.limit, self.limit)

    def step(self):
        if self.hanging:
            left = self.height - self.data.mocap_pos[0][2]
            self.data.mocap_pos[0][2] += np.clip(left, -.15 * STEP, .15 * STEP)
            if self.height < self.floor and left > -.001:
                self.data.eq_active[0] = self.model.geom_rgba[self.rope, 3] = 0
        mujoco.mj_step(self.model, self.data)

    @property
    def down(self):
        """The direction of gravity as the body feels it. (0, 0, -1) while it is upright."""
        w, x, y, z = self.data.qpos[3:7]
        return np.array([2 * (w * y - x * z), -2 * (w * x + y * z), 2 * (x * x + y * y) - 1])

    @property
    def fallen(self):
        return self.data.qpos[2] < .45 or self.down[2] > -.55

    @property
    def angles(self):
        """Roll, pitch and yaw."""
        w, x, y, z = self.data.qpos[3:7]
        return np.array([np.arctan2(2 * (w * x + y * z), 1 - 2 * (x * x + y * y)),
                         np.arcsin(np.clip(2 * (w * y - z * x), -1, 1)),
                         np.arctan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))])
