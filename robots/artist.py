"""Draws the simulation.

MuJoCo brings a physically based renderer along (Filament): light, shadows and surfaces as in reality. It needs a graphics
card with OpenGL 4.1. Everywhere else the simple renderer of MuJoCo draws the same maps.
"""
import ctypes
import subprocess
import sys
import time
from pathlib import Path
import mujoco
import numpy as np
from robots.looks import SHOWN

LARGEST = 1920, 1200        # points that are drawn at most
SLOW = .15                  # seconds for a small picture. A graphics card needs about .01


def groups():
    """The visible parts of the robot are in group 1."""
    option = mujoco.MjvOption()
    option.geomgroup[:] = 0
    option.geomgroup[[1, SHOWN]] = 1
    return option


class Resource(ctypes.Structure):       # mjResource in mjplugin.h
    _fields_ = [("name", ctypes.c_char_p), ("data", ctypes.c_void_p), ("vfs", ctypes.c_void_p), ("timestamp", ctypes.c_char * 512),
                ("provider", ctypes.c_void_p)]


OPEN = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.POINTER(Resource))
READ = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.POINTER(Resource), ctypes.POINTER(ctypes.c_void_p))
CLOSE = ctypes.CFUNCTYPE(None, ctypes.POINTER(Resource))


class Provider(ctypes.Structure):       # mjpResourceProvider
    _fields_ = [("prefix", ctypes.c_char_p), ("open", OPEN), ("read", READ), ("close", CLOSE),
                *[(name, ctypes.c_void_p) for name in ("mount", "unmount", "modified", "write", "data")]]


class Real:
    """The renderer asks for its own files by name, for example `filament:pbr.filamat`, and Python has to hand them over."""
    FOLDER, files, provider = Path(mujoco.__file__).parent / "experimental" / "studio" / "assets", {}, None

    def __init__(self):
        from mujoco.experimental.studio import renderer
        if not Real.provider:
            library = ctypes.CDLL(str(Path(mujoco.__file__).with_name("mujoco.dll")))
            Real.provider = provider = Provider()
            library.mjp_defaultResourceProvider(ctypes.byref(provider))
            provider.prefix, provider.open, provider.read, provider.close = b"filament", OPEN(self.open), READ(self.read), CLOSE(lambda resource: None)
            library.mjp_registerResourceProvider(ctypes.byref(provider))
        self.renderer, self.option = renderer.Renderer("opengl"), groups()

    @classmethod
    def file(cls, resource):
        name = resource.contents.name.decode().split(":", 1)[-1].split("/")[-1]
        if name not in cls.files and (cls.FOLDER / name).is_file():
            cls.files[name] = (cls.FOLDER / name).read_bytes()          # kept, because the renderer goes on reading there
        return cls.files.get(name)

    @classmethod
    def open(cls, resource):
        return int(cls.file(resource) is not None)

    @classmethod
    def read(cls, resource, target):
        data = cls.file(resource)
        target[0] = ctypes.cast(ctypes.c_char_p(data), ctypes.c_void_p)
        return len(data)

    def prepare(self, model):
        self.model = model
        self.renderer.Init(model)

    def shoot(self, data, camera, width, height):
        """Rows from above to below, 3 bytes for each point."""
        return np.frombuffer(self.renderer.Render(self.model, data, None, camera, self.option, width, height), np.uint8).reshape(height, width, 3)


class Simple:
    def __init__(self):
        self.gl, self.option, self.context = mujoco.GLContext(*LARGEST), groups(), None
        self.gl.make_current()

    def prepare(self, model):
        if self.context:
            self.context.free()
        self.model, self.scene = model, mujoco.MjvScene(model, maxgeom=1000)
        self.context = mujoco.MjrContext(model, mujoco.mjtFontScale.mjFONTSCALE_100)
        mujoco.mjr_setBuffer(mujoco.mjtFramebuffer.mjFB_OFFSCREEN, self.context)

    def shoot(self, data, camera, width, height):
        mujoco.mjv_updateScene(self.model, data, self.option, None, camera, mujoco.mjtCatBit.mjCAT_ALL, self.scene)
        area, pixels = mujoco.MjrRect(0, 0, width, height), np.empty((height, width, 3), np.uint8)
        mujoco.mjr_render(area, self.scene, self.context)
        mujoco.mjr_readPixels(pixels, None, area, self.context)
        return pixels[::-1].copy()


def test():
    """Draws a ball. Whether that works is only known afterwards: some graphics drivers end the whole program."""
    ctypes.windll.kernel32.SetErrorMode(3)          # then without a message from Windows
    model = mujoco.MjModel.from_xml_string(f"""<mujoco><worldbody><light pos="1 1 3" dir="-1 -1 -3"/>
        <geom size=".4" rgba="1 .1 .1 1" group="{SHOWN}"/></worldbody></mujoco>""")
    data, camera, artist = mujoco.MjData(model), mujoco.MjvCamera(), Real()
    mujoco.mj_forward(model, data)
    camera.distance = 1.5
    artist.prepare(model)
    for _ in range(4):
        start = time.perf_counter()
        picture = artist.shoot(data, camera, 640, 400)
    red, _, blue = picture[200, 320].astype(int)
    return red > blue + 40 and time.perf_counter() - start < SLOW


class Choice:
    """Tries the better renderer in a program of its own, while this one goes on starting."""
    def __init__(self):
        self.trial = subprocess.Popen([sys.executable, "-c", "import os; from robots.artist import test; os._exit(0 if test() else 1)"],
                                      creationflags=subprocess.CREATE_NO_WINDOW, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def artist(self):
        try:
            good = self.trial.wait(20) == 0
        except subprocess.TimeoutExpired:
            self.trial.kill()
            good = False
        return Real() if good else Simple()
