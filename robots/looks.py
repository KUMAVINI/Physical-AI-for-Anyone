"""What things look like: surfaces, round shapes, light, and how they get into a model.

There are no picture and no shape files. The surfaces are drawn in Rust, see fast/src/pictures.rs, and the shapes here.
"""
import mujoco
import numpy as np
from robots.fast import pictures

ROLE, KIND = mujoco.mjtTextureRole, mujoco.mjtTexture
SOLID, SHOWN = 2, 4         # groups: things to touch are never drawn, and things that are drawn cannot be touched

# name: (surface, metres that one picture covers to the right and upwards, more for the material). Without metres the
# picture covers the whole shape. Materials without a surface have only a colour.
LOOKS = {
    "grass": ("grass", (4, 4), {}), "chalk": ("chalk", (2, 2), {}), "concrete": ("concrete", (4, 4), {}),
    "tiles": ("tiles", (1, 1), {}), "oak": ("oak", (2.4, 1.7), {}), "pine": ("pine", (1.3, .5), {"roughness": .85}),
    "beech": ("beech", (1.6, .8), {"roughness": .5}), "walnut": ("walnut", (1.6, .8), {"roughness": .45}), "plaster": ("plaster", (2, 2), {"roughness": .9}),
    "panel": ("panel", (1, 1), {}), "shutter": ("shutter", (1, .5), {}), "cloth": ("cloth", (.2, .2), {}),
    "pile": ("pile", (.7, .7), {}), "carpet": ("carpet", None, {}), "carton": ("carton", None, {"roughness": .85}),
    "gloss": ("dust", (1, 1), {"roughness": .16}), "paint": ("dust", (1, 1), {"roughness": .42}),
    "matt": ("dust", (1, 1), {"roughness": .85}), "steel": ("dust", (1, 1), {"roughness": .38, "metallic": 1}),
    "hazard": ("hazard", (.4, .4), {}), "board": ("board", (12, .57), {"emission": .5}), "film": ("film", None, {"emission": 1.}),
    "exit": ("exit", None, {"emission": .8}), "glow": (None, None, {"emission": 1.}), "glass": (None, None, {"roughness": .05}),
    **{f"crowd {k}": (f"crowd {k}", (16, .95), {}) for k in range(3)}, **{f"art {k}": (f"art {k}", None, {}) for k in range(2)},
    **{f"{kind} {words}": (f"{kind} {words}", None, {}) for kind, words in (("sign", "A1"), ("sign", "A2"), ("sign", "B1"), ("sign", "B2"),
                                                                         ("dock", "1"), ("dock", "2"))},
}


class Shape:
    """Triangles with their directions and their places in the picture. The places are in metres, see LOOKS."""
    def __init__(self, points, normals, places, faces):
        self.points, self.normals, self.places, self.faces = points, normals, places, faces

    def at(self, x=0., y=0., z=0., turn=0., tilt=0., lean=0., size=1.):
        """A copy somewhere else, turned by degrees around z, y and x."""
        (a, b), (c, d), (e, f) = ((np.cos(w), np.sin(w)) for w in np.radians((turn, tilt, lean)))
        way = np.array([[a, -b, 0], [b, a, 0], [0, 0, 1]]) @ [[c, 0, d], [0, 1, 0], [-d, 0, c]] @ [[1, 0, 0], [0, e, -f], [0, f, e]]
        return Shape(self.points @ way.T * size + (x, y, z), self.normals @ way.T, self.places * size, self.faces)

    def __add__(self, other):
        return join([self, other])


def join(shapes):
    starts = np.cumsum([0] + [len(shape.points) for shape in shapes])
    return Shape(*(np.concatenate([getattr(shape, part) for shape in shapes]) for part in ("points", "normals", "places")),
                 np.concatenate([shape.faces + start for shape, start in zip(shapes, starts)]))


def both(shape):
    """To be seen from the back as well. Usually only fronts are drawn, so that a wall does not hide what is behind it."""
    return shape + Shape(shape.points, -shape.normals, shape.places, shape.faces[:, ::-1])


def net(rows, columns, flip=False):
    """Two triangles for each cell of a grid of points."""
    i = (np.arange(rows - 1)[:, None] * columns + np.arange(columns - 1)[None]).ravel()
    faces = np.concatenate([np.stack([i, i + columns, i + columns + 1], 1), np.stack([i, i + columns + 1, i + 1], 1)])
    return faces[:, ::-1] if flip else faces


def block(x, y, z, edge=.01, steps=2, cells=1, bulge=0., whole=False):
    """A box around the middle with round edges, or with sharp ones if `edge` is 0.

    `bulge` makes its sides swell like a cushion. With `whole` one picture covers each side.
    """
    half, parts = np.array([x, y, z], float) / 2, []
    edge = min(edge, half.min() * .98)
    corner = np.tan(np.linspace(-np.pi / 4, 0, steps + 1))
    for axis in range(3):
        u, v = (axis + 1) % 3, (axis + 2) % 3
        lines = [np.concatenate([edge * corner - h, np.linspace(-h, h, cells + 1)[1:-1], h - edge * corner[::-1]])
                 for h in half[[u, v]] - edge] if edge else [np.array([-h, h]) for h in half[[u, v]]]
        a, b = np.meshgrid(*lines, indexing="ij")
        for side in (1, -1):
            points = np.empty((*a.shape, 3))
            points[..., axis], points[..., u], points[..., v] = side * half[axis], a, b
            inner = points.clip(edge - half, half - edge)
            normals = points - inner
            if not edge:
                normals[..., axis] = side
            normals /= np.linalg.norm(normals, axis=-1, keepdims=True)
            points = inner + edge * normals
            if bulge:
                s, t = a / half[u], b / half[v]
                points[..., axis] += side * bulge * (1 - s * s) * (1 - t * t)
                normals[..., u] += 2 * bulge * s * (1 - t * t) / half[u]
                normals[..., v] += 2 * bulge * t * (1 - s * s) / half[v]
                normals /= np.linalg.norm(normals, axis=-1, keepdims=True)
            places = np.dstack((-side * b, a) if axis == 1 else (side * a, b))     # to the right and upwards, seen from there
            if whole:
                places = (places / half[[(1, 2), (0, 2), (0, 1)][axis],] + 1) / 2 * (.5, 1) + (.5 * (axis == 2), 0)
            parts.append(Shape(points.reshape(-1, 3), normals.reshape(-1, 3), places.reshape(-1, 2), net(*a.shape, side < 0)))
    return join(parts)


def lathe(line, sides=36):
    """A line of (radius, height) turned around z, from below to above. A point that comes twice makes a sharp edge."""
    line, parts = np.array(line, float), []
    stops = [0] + [i + 1 for i in range(len(line) - 1) if (line[i] == line[i + 1]).all()] + [len(line)]
    angle = np.linspace(0, 2 * np.pi, sides + 1)
    for run in (line[a:b] for a, b in zip(stops, stops[1:]) if b - a > 1):
        slope = np.gradient(run, axis=0)
        slope /= np.linalg.norm(slope, axis=1, keepdims=True)
        points = np.dstack(np.broadcast_arrays(run[:, :1] * np.cos(angle), run[:, :1] * np.sin(angle), run[:, 1:]))
        normals = np.dstack(np.broadcast_arrays(slope[:, 1:] * np.cos(angle), slope[:, 1:] * np.sin(angle), -slope[:, :1]))
        length = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(run, axis=0), axis=1))])
        places = np.dstack(np.broadcast_arrays(angle[None] * run[:, 0].max(), length[:, None]))
        parts.append(Shape(points.reshape(-1, 3), normals.reshape(-1, 3), places.reshape(-1, 2), net(len(run), sides + 1, True)))
    return join(parts)


def rod(radius, length, sides=20, edge=.004):
    """Upright from the floor, closed at both ends."""
    edge = min(edge, radius * .5, length * .5)
    corners = (radius - edge, 0), (radius, edge), (radius, length - edge), (radius - edge, length)
    return lathe([(0, 0), *(corner for corner in corners for _ in range(2)), (0, length)], sides)


def pipe(points, radius, sides=10):
    """Bent through these points."""
    points = np.array(points, float)
    ahead = np.gradient(points, axis=0)
    ahead /= np.linalg.norm(ahead, axis=1, keepdims=True)
    side = np.cross(ahead, (0, 0, 1) if np.abs(ahead[:, 2]).max() < .9 else (.3, .95, 0))
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    angle = np.linspace(0, 2 * np.pi, sides + 1)[:, None]
    normals = np.stack([np.cos(angle) * s + np.sin(angle) * np.cross(s, a) for s, a in zip(side, ahead)])
    length = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))])
    places = np.dstack(np.broadcast_arrays(angle.T * radius, length[:, None]))
    return Shape((points[:, None] + radius * normals).reshape(-1, 3), normals.reshape(-1, 3), places.reshape(-1, 2),
                 net(len(points), sides + 1))


def sheet(wide, high, waves=0, depth=0., whole=False):
    """Upright, to be seen from -y. With waves it hangs like a curtain."""
    x = np.linspace(-wide / 2, wide / 2, max(2, waves * 12 + 1))
    phase = x / wide * waves * 2 * np.pi
    y, slope = depth * np.sin(phase), depth * np.cos(phase) * waves * 2 * np.pi / wide
    points = np.stack([np.stack([x, y, np.full_like(x, z)], 1) for z in (0, high)])
    normals = np.stack([slope, -np.ones_like(x), np.zeros_like(x)], 1) / np.sqrt(slope ** 2 + 1)[:, None]
    places = np.stack([np.stack([x / wide + .5, np.full_like(x, z)] if whole else [x, np.full_like(x, z * high)], 1) for z in (0, 1)])
    return Shape(points.reshape(-1, 3), np.concatenate([normals] * 2), places.reshape(-1, 2), net(2, len(x), True))


def tile(wide, deep, whole=False):
    """Flat on the floor. Turned by lean=180 it is a ceiling."""
    corners = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)]) / 2.
    return Shape(np.concatenate([corners * (wide, deep), np.zeros((4, 1))], 1), np.tile((0., 0, 1), (4, 1)),
                 corners + .5 if whole else corners * (wide, deep), np.array([(0, 1, 2), (0, 2, 3)]))


def stripe(points, wide, closed=False):
    """A flat line on the floor through these points."""
    points = np.array(list(points) + [points[0]] * closed, float)
    ahead = np.gradient(points, axis=0)
    if closed:
        ahead[0] = ahead[-1] = points[1] - points[-2]
    side = np.stack([-ahead[:, 1], ahead[:, 0]], 1) / np.linalg.norm(ahead, axis=1, keepdims=True) * wide / 2
    flat = np.stack([points + side, points - side])
    return Shape(np.dstack([flat, np.zeros(flat.shape[:2])]).reshape(-1, 3), np.tile((0., 0, 1), (2 * len(points), 1)),
                 flat.reshape(-1, 2), net(2, len(points)))


def arc(x, y, radius, start=0., stop=360.):
    """Points on a circle, by degrees."""
    angle = np.radians(np.linspace(start, stop, max(3, int(abs(stop - start) / 5)) + 1))
    return np.stack([x + radius * np.cos(angle), y + radius * np.sin(angle)], 1)


def leaf(long, wide, droop=.5):
    """It starts at the stem and bends down."""
    t = np.linspace(0, 1, 9)
    bend, half = 1.6 * droop * t, wide / 2 * np.sin(np.pi * t ** .75) ** .8 + .002
    x, z = long * np.sin(bend) / (1.6 * droop), long * (np.cos(bend) - 1) / (1.6 * droop)
    points = np.stack([np.stack([x, side * half, z + np.abs(side) * half * .35], 1) for side in (-1, 0, 1)])
    normals = np.stack([np.stack([np.sin(bend), np.full_like(t, -side * .35), np.cos(bend)], 1) for side in (-1, 0, 1)])
    normals /= np.linalg.norm(normals, axis=2, keepdims=True)
    places = np.dstack(np.broadcast_arrays(t[None] * long, np.array([[-wide], [0], [wide]]) / 2))
    return both(Shape(points.reshape(-1, 3), normals.reshape(-1, 3), places.reshape(-1, 2), net(3, 9, True)))


class Stage:
    """Puts everything into a model. Whatever never moves becomes one mesh for each look, which is quick to draw."""
    def __init__(self, spec):
        self.spec, self.world, self.still, self.count = spec, spec.worldbody, {}, 0

    def set(self, **values):
        """Settings of the PBR renderer: cg_exposure stands for filament.cg.exposure, and so on."""
        for name, value in values.items():
            value = np.atleast_1d(np.asarray(value, float))
            self.spec.add_numeric(name="filament." + name.replace("_", ".", 1), data=value, size=len(value))

    def picture(self, name, kind=KIND.mjTEXTURE_2D, layer=0):
        """One layer of a surface: 0 colours, 1 slopes, 2 roughness."""
        full = f"{name} {kind.name[10:].lower()} {layer}"
        if not self.spec.texture(full):
            data = pictures(name)[layer]
            space = mujoco.mjtColorSpace.mjCOLORSPACE_LINEAR if layer else mujoco.mjtColorSpace.mjCOLORSPACE_SRGB
            self.spec.add_texture(name=full, type=kind, colorspace=space, height=data.shape[0], width=data.shape[1],
                                  nchannel=3).data = data.tobytes()
        return full

    def look(self, name, colour=(1, 1, 1)):
        """The material with this look in this colour."""
        key = name if tuple(colour) == (1, 1, 1) else name + "".join(f" {part:.3g}" for part in colour)
        if not self.spec.material(key):
            surface, _, more = LOOKS[name]
            bumpy = surface and len(pictures(surface)) > 1
            material = self.spec.add_material(name=key, rgba=[*colour, 1][:4], **{
                "roughness": 1 if bumpy else .5, "metallic": 0, "specular": .5} | more)
            if surface:
                material.textures[ROLE.mjTEXROLE_RGB] = self.picture(surface)
            if bumpy:
                material.textures[ROLE.mjTEXROLE_NORMAL] = self.picture(surface, layer=1)
                if "roughness" not in more:
                    material.textures[ROLE.mjTEXROLE_ORM] = self.picture(surface, layer=2)
            if surface and "emission" in more:
                material.textures[ROLE.mjTEXROLE_EMISSIVE] = self.picture(surface)
        return key

    def around(self, sky, light, power):
        """What can be seen behind everything, and the soft light that comes from all sides."""
        self.picture(sky, KIND.mjTEXTURE_SKYBOX)
        self.world.add_light(type=mujoco.mjtLightType.mjLIGHT_IMAGE, texture=self.picture(light, KIND.mjTEXTURE_CUBE), intensity=power,
                             diffuse=[0] * 3, specular=[0] * 3, castshadow=False)

    def light(self, pos, aim, power, colour=(1, 1, 1), radius=.03, angle=None, shadow=True, body=None, classic=.5):
        """The sun, or a lamp with an `angle`. `power` is for the PBR renderer, `classic` for the simple one."""
        way = np.subtract(aim, pos) / np.linalg.norm(np.subtract(aim, pos))
        kind = mujoco.mjtLightType.mjLIGHT_DIRECTIONAL if angle is None else mujoco.mjtLightType.mjLIGHT_SPOT
        (body or self.world).add_light(
            pos=pos, dir=way, type=kind, intensity=power, diffuse=np.multiply(colour, classic), specular=[.2 * classic] * 3,
            castshadow=shadow, bulbradius=radius, range=60, cutoff=angle or 45, exponent=0,
            mode=mujoco.mjtCamLight.mjCAMLIGHT_TRACK if body else mujoco.mjtCamLight.mjCAMLIGHT_FIXED)

    def solid(self, half, pos, body=None, kind=mujoco.mjtGeom.mjGEOM_BOX, **more):
        """An invisible shape to touch. conaffinity 3: it meets the robot, its toes, the floor and other things."""
        (body or self.world).add_geom(type=kind, size=[*half, 0, 0][:3], pos=pos, group=SOLID, rgba=[.4, .6, .9, .5],
                                      **{"conaffinity": 3} | more)

    def show(self, look, shape, body=None, colour=(1, 1, 1)):
        """Something that can only be seen. On a body it moves along with it."""
        key = self.look(look, colour)
        shape = Shape(shape.points, shape.normals, shape.places / (LOOKS[look][1] or (1, 1)) * (1, -1), shape.faces)
        if body is None:
            self.still.setdefault(key, []).append(shape)
        else:
            self.mesh(key, shape, body)

    def mesh(self, key, shape, body):
        self.count += 1
        name, faces = f"shape{self.count}", shape.faces.ravel()
        self.spec.add_mesh(name=name, uservert=shape.points.ravel(), usernormal=shape.normals.ravel(), usertexcoord=shape.places.ravel(),
                           userface=faces, userfacenormal=faces, userfacetexcoord=faces, inertia=mujoco.mjtMeshInertia.mjMESH_INERTIA_SHELL)
        body.add_geom(type=mujoco.mjtGeom.mjGEOM_MESH, meshname=name, material=key, group=SHOWN, contype=0, conaffinity=0, mass=0)

    def finish(self):
        for key, shapes in self.still.items():
            self.mesh(key, join(shapes), self.world)
        self.still = {}
