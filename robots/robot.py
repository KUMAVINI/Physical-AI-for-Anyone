"""The body: the official MuJoCo model of the G1 with 29 joints, its motors and its sensors."""
import mujoco
import numpy as np
from robots import FILES
from robots.looks import SHOWN, SOLID, Stage
from robots.maps import MAPS

JOINTS = 29
LEG = "hip_pitch hip_roll hip_yaw knee ankle_pitch ankle_roll".split()
ARM = "shoulder_pitch shoulder_roll shoulder_yaw elbow wrist_roll wrist_pitch wrist_yaw".split()
NAMES = [f"{side}_{joint}" for side in ("left", "right") for joint in LEG] + ["waist_yaw", "waist_roll", "waist_pitch"]
NAMES += [f"{side}_{joint}" for side in ("left", "right") for joint in ARM]        # in the order of the SDK
STEP = .002             # seconds; the motors and the messages of the G1 run with 500 Hz as well
HANG = .07              # metres below the feet while the robot hangs on the rope
HIDDEN = 3              # group of what is neither drawn nor seen by the laser
# Standing with bent knees, in the order of the SDK: two legs, waist, two arms
STAND = np.array([-.1, 0, 0, .3, -.2, 0] * 2 + [0, 0, 0] + [0, .25, 0, .97, .15, 0, 0] + [0, -.25, 0, .97, -.15, 0, 0])


def scene(place):
    """The model of Unitree on a map."""
    # Read here, because MuJoCo itself does not find files in a folder with Korean letters.
    meshes = {path.name: path.read_bytes() for path in (FILES / "g1" / "meshes").iterdir()}
    spec = mujoco.MjSpec.from_string((FILES / "g1" / "g1_29dof.xml").read_text(encoding="utf-8"), assets=meshes)
    spec.option.timestep = STEP
    spec.stat.center, spec.stat.extent = [0, 0, .7], 2
    spec.visual.headlight.ambient, spec.visual.headlight.diffuse = [.35] * 3, [.25] * 3
    spec.visual.headlight.specular = [.1] * 3
    spec.visual.quality.shadowsize, spec.visual.quality.offsamples = 4096, 4
    spec.visual.map.znear, spec.visual.map.zfar, spec.visual.map.shadowclip = .02, 40, 5    # shadows on a whole map
    spec.visual.global_.offwidth, spec.visual.global_.offheight = 1920, 1200
    stage = Stage(spec)
    # The shells are light and the joints dark. The colours stay in the geoms, because the head can light up.
    for name, rough in (("shell", .38), ("joint", .55)):
        spec.add_material(name=name, roughness=rough, metallic=0, specular=.5)
    for body in spec.bodies[1:]:
        for part in body.geoms:
            if part.type == mujoco.mjtGeom.mjGEOM_MESH and part.contype == 0:
                light = part.rgba[0] > .5
                part.material, part.rgba = ("shell", [.86, .87, .88, 1]) if light else ("joint", [.10, .105, .115, 1])
    # The model has an open face. On the real one there is dark glass.
    spec.add_material(name="visor", roughness=.12, metallic=0, specular=.6, rgba=[.02, .022, .028, 1])
    spec.body("torso_link").add_geom(type=mujoco.mjtGeom.mjGEOM_ELLIPSOID, pos=[0, 0, .383], size=[.043, .05, .056], material="visor",
                                     group=1, contype=0, conaffinity=0, mass=0)
    # What can be seen of the floor belongs to the map.
    spec.worldbody.add_geom(name="floor", type=mujoco.mjtGeom.mjGEOM_PLANE, size=[0, 0, .05], group=HIDDEN)
    # A rope like in a laboratory: the hook can be moved freely and holds the upper body as soon as the weld is active.
    hook = spec.worldbody.add_body(name="hook", mocap=True)
    hook.add_geom(name="rope", type=mujoco.mjtGeom.mjGEOM_CAPSULE, fromto=[0, 0, .4, 0, 0, 5], size=[.006, 0, 0],
                  rgba=[.95, .75, .3, 1], contype=0, conaffinity=0, group=HIDDEN)
    weld = spec.add_equality(name="hook", type=mujoco.mjtEq.mjEQ_WELD, objtype=mujoco.mjtObj.mjOBJ_BODY,
                             name1="hook", name2="torso_link", active=False)
    weld.data = [0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 1]
    # The model has only the four corners of each sole. These shoes touch things, but neither the floor nor the robot.
    for side in ("left", "right"):
        spec.body(f"{side}_ankle_roll_link").add_geom(type=mujoco.mjtGeom.mjGEOM_BOX, pos=[.04, 0, 0], mass=0,
                                                      size=[.09, .035, .03], contype=2, conaffinity=0, group=HIDDEN)
    # In the face, looking ahead and down, so that it sees the floor in front of its feet as well as the horizon.
    turned, tilt = np.zeros(4), np.radians(33)
    mujoco.mju_mat2Quat(turned, np.array([0, np.sin(tilt), -np.cos(tilt), -1, 0, 0, 0, np.cos(tilt), np.sin(tilt)]))
    spec.body("torso_link").add_camera(name="eyes", pos=[.08, 0, .41], quat=turned, fovy=70)
    place.build(stage)
    stage.finish()
    return spec.compile()


class Robot:
    def __init__(self, place=MAPS["studio"]):
        self.map, self.model = place, scene(place)
        self.data = mujoco.MjData(self.model)
        self.joints, self.rates = self.data.qpos[7:7 + JOINTS], self.data.qvel[6:6 + JOINTS]
        self.torso, self.rope = self.model.body("torso_link").id, self.model.geom("rope").id
        self.hook = self.model.body("hook").id       # the bodies before it are the robot, those behind it are things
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
        self.limit = self.model.jnt_actfrcrange[1:1 + JOINTS, 1].copy()      # of every motor in Nm
        self.start()

    def start(self, random=None):
        """Robot and things at the beginning. With `random` they lie elsewhere each time."""
        mujoco.mj_resetData(self.model, self.data)
        self.map.arrange(self, random)
        self.stand(yaw=0. if random is None else random.uniform(-.4, .4))

    def stand(self, x=0., y=0., yaw=0.):
        """Put it on its feet at this place. All things stay where they are."""
        data, things = self.data, (self.data.qpos[7 + JOINTS:].copy(), self.data.mocap_pos.copy())
        mujoco.mj_resetData(self.model, data)
        data.qpos[7 + JOINTS:], data.mocap_pos[:] = things
        data.qpos[:2], data.qpos[3:7], self.joints[:] = (x, y), (np.cos(yaw / 2), 0, 0, np.sin(yaw / 2)), STAND
        self.model.geom_group[self.rope] = HIDDEN
        mujoco.mj_kinematics(self.model, data)
        data.qpos[2] -= min(data.geom_xpos[i][2] - self.model.geom_size[i][0] for i in self.feet)
        mujoco.mj_forward(self.model, data)

    def hang(self):
        """On the rope, so that it cannot fall while a script moves every single motor."""
        data, yaw = self.data, self.angles[2]
        data.mocap_pos[0], data.mocap_quat[0] = data.xpos[self.torso], (np.cos(yaw / 2), 0, 0, np.sin(yaw / 2))
        self.floor = data.xpos[self.torso][2]
        self.height = self.floor + HANG
        data.eq_active[0], self.model.geom_group[self.rope] = 1, SHOWN

    def lower(self):
        """Down to the floor. The rope comes off there."""
        self.height = self.floor - .01

    @property
    def hanging(self):
        return bool(self.data.eq_active[0])

    def drive(self, q, dq, tau, kp, kd):
        """What the boards of the motors do: a spring and a damper around the target."""
        self.data.ctrl[:] = np.clip(tau + kp * (q - self.joints) + kd * (dq - self.rates), -self.limit, self.limit)

    def step(self):
        if self.hanging:
            left = self.height - self.data.mocap_pos[0][2]
            self.data.mocap_pos[0][2] += np.clip(left, -.15 * STEP, .15 * STEP)
            if self.height < self.floor and left > -.001:
                self.data.eq_active[0], self.model.geom_group[self.rope] = 0, HIDDEN
        mujoco.mj_step(self.model, self.data)

    @property
    def down(self):
        """The direction of gravity as the body feels it. (0, 0, -1) while it is upright."""
        w, x, y, z = self.data.qpos[3:7]
        return np.array([2 * (w * y - x * z), -2 * (w * x + y * z), 2 * (x * x + y * y) - 1])

    @property
    def touching(self):
        """Does any part of it touch a thing?"""
        pairs = self.data.contact.geom
        bodies = self.model.geom_bodyid[pairs]
        own, thing = (bodies > 0) & (bodies < self.hook), self.model.geom_group[pairs] == SOLID
        return bool((own.any(1) & thing.any(1)).any())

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
