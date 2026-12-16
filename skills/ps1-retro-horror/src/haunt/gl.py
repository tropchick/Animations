"""One GL 3.3+ context. Static batches persist; two tiny streams update per frame."""

import os
from dataclasses import dataclass, field
from pathlib import Path
import numpy as np
from . import ROOT
from .materials import atlas, NAMES
from .math3 import v, lens
from .mesh import Mesh, STRIDE

DEFAULT = {
    "ambient": (0.31, 0.345, 0.33),
    "key_pos": (-1, 2.65, 1.8),
    "key_aim": (0, 0.35, -0.4),
    "key": (1.05, 1.15, 0.84),
    "fill_pos": (-4, 1.9, -2),
    "fill": (0.46, 0.61, 0.7),
    "rim_pos": (2, 2.0, -1.6),
    "rim": (0.44, 0.55, 0.42),
    "torch_pos": (0, 1.3, 1),
    "torch_dir": (0, 0, -1),
    "flash": 0.0,
    "fog": 0.048,
    "fog_color": (0.105, 0.156, 0.148),
    "wetness": 0.72,
    "exposure": 1.0,
    "grade": (0.99, 1.0, 0.98),
    "warp": 0.13,
    "snap": 0.24,
    "dither": 0.78,
    "levels": 47.0,
    "grain": 0.008,
    "vignette": 0.44,
    "bloom": 0.55,
    "alarm": 0.0,
    "scan": 0.0,
    "ghost": 0.0,
    "static_fx": 0.0,
    "fade": 1.0,
    "shadow_fov": 110.0,
}


@dataclass
class Frame:
    eye: tuple = (0, 1.0, 4.0)
    aim: tuple = (0, 0.96, 0)
    fov: float = 42.0
    roll: float = 0.0
    light: dict = field(default_factory=dict)
    opaque: Mesh = field(default_factory=Mesh)
    alpha: Mesh = field(default_factory=Mesh)
    marks: dict = field(default_factory=dict)
    shot: str = "shot"


def context():
    os.environ.setdefault("LP_NUM_THREADS", "3")
    import moderngl as gl

    choice = os.environ.get("HAUNT_GL")
    choices = [choice] if choice else (["egl", "default"] if os.name == "posix" else ["default"])
    why = []
    for mode in choices:
        try:
            return gl.create_standalone_context(
                require=330, **({} if mode == "default" else {"backend": mode})
            )
        except Exception as exc:
            why.append(f"{mode}: {exc}")
    raise RuntimeError("No OpenGL 3.3 context. Check Mesa EGL or native driver. " + "; ".join(why))


def inputs(program, settings):
    for k, value in settings.items():
        if k not in program:
            continue
        if isinstance(value, np.ndarray) and value.ndim == 2:
            program[k].write(np.ascontiguousarray(value.T, dtype="f4"))
        elif isinstance(value, (list, np.ndarray, tuple)):
            program[k].value = tuple(float(x) for x in value)
        else:
            program[k].value = value


class Batch:
    def __init__(self, c, mesh, shadow):
        self.c = c
        self.mesh = mesh
        self.shadow = shadow
        self.n = 0
        self.buf = None

    def load(self, data):
        self.n = len(data)
        if not self.n:
            return
        if self.buf is None:
            self.buf = self.c.buffer(reserve=max(2048, data.nbytes), dynamic=True)
            self.lit = self.c.vertex_array(
                self.mesh,
                [
                    (
                        self.buf,
                        "3f 3f 2f 1f 3f 3f",
                        "in_pos",
                        "in_normal",
                        "in_uv",
                        "in_layer",
                        "in_tint",
                        "in_fx",
                    )
                ],
            )
            self.depth = self.c.vertex_array(
                self.shadow, [(self.buf, "3f 36x 3f", "in_pos", "in_fx")]
            )
        if self.buf.size < data.nbytes:
            self.buf.orphan(data.nbytes * 2)
        self.buf.write(np.ascontiguousarray(data, dtype="f4"))

    def release(self):
        if self.buf is not None:
            self.lit.release()
            self.depth.release()
            self.buf.release()
            self.buf = None
            self.n = 0

    def draw(self, shadow=False):
        if self.n:
            (self.depth if shadow else self.lit).render(vertices=self.n)


class Painter:
    def __init__(self, size=(640, 360), shadow_size=768, cache=None, seed=66):
        import moderngl as gl

        self.gl = gl
        self.c = c = context()
        self.w, self.h = size
        self.description = c.info["GL_RENDERER"]

        def program(name):
            src = ROOT / "shaders" / name
            return c.program(
                vertex_shader=src.with_suffix(".vert").read_text("utf-8"),
                fragment_shader=src.with_suffix(".frag").read_text("utf-8"),
            )

        self.mesh = program("mesh")
        self.shadow = program("shadow")
        self.screen = program("screen")
        self.static, self.move, self.alpha = [Batch(c, self.mesh, self.shadow) for _ in range(3)]
        self.full = c.vertex_array(self.screen, [])
        if cache is not None:
            cache = Path(cache)
            cache.mkdir(parents=True, exist_ok=True)
            plate = cache / f"plates-{seed}.npy"
            if not plate.exists():
                tmp = plate.with_suffix(f".{os.getpid()}.npy")
                np.save(tmp, atlas(seed))
                tmp.replace(plate)
            pixels = np.load(plate, allow_pickle=False)
        else:
            pixels = atlas(seed)
        self.plates = c.texture_array((256, 256, len(NAMES)), 3, pixels.tobytes(), alignment=1)
        self.plates.filter = (gl.NEAREST, gl.NEAREST)
        self.depth = c.depth_texture((shadow_size, shadow_size))
        self.depth.repeat_x = self.depth.repeat_y = False
        self.depth.compare_func = ""
        self.depth.filter = (gl.NEAREST, gl.NEAREST)
        self.light = c.framebuffer(depth_attachment=self.depth)

        def target():
            tex = c.texture(size, 4)
            tex.filter = (gl.NEAREST, gl.NEAREST)
            tex.repeat_x = tex.repeat_y = False
            return tex, c.framebuffer([tex], c.depth_renderbuffer(size))

        self.image, self.main = target()
        self.mirror, self.back = target()
        self.final, self.out = target()
        inputs(self.mesh, dict(plates=0, shadow_map=1, mirror_map=2, resolution=size))
        inputs(self.screen, dict(frame=3, resolution=size))
        self.kept = None
        c.blend_func = gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA

    def render(self, static, f, clock, settings=None):
        opts = {**DEFAULT, **f.light, **(settings or {})}
        c = self.c
        gl = self.gl
        if static is not self.kept:
            self.static.load(static)
            self.kept = static
        self.move.load(f.opaque.data())
        self.alpha.load(f.alpha.data())
        mat = lens(v(f.eye), v(f.aim), f.fov, self.w / self.h, f.roll)
        light = lens(v(opts["key_pos"]), v(opts["key_aim"]), opts["shadow_fov"], 1.0)
        eye = v(f.eye)
        self.light.use()
        c.enable_only(gl.DEPTH_TEST)
        self.light.clear(depth=1)
        inputs(self.shadow, dict(light_vp=light))
        self.static.draw(True)
        self.move.draw(True)
        self.plates.use(0)
        self.depth.use(1)
        inputs(self.mesh, opts)
        inputs(self.mesh, dict(clock=clock, light_vp=light))
        for mirror in ([True, False] if opts["wetness"] > 0.001 else [False]):
            fb = self.back if mirror else self.main
            fb.use()
            fb.clear(*opts["fog_color"], 1.0, depth=1)
            (self.image if mirror else self.mirror).use(2)
            inputs(
                self.mesh,
                dict(
                    eye=eye * v(1, -1, 1) if mirror else eye,
                    reflection=mirror,
                    vp=mat @ np.diag([1.0, -1.0, 1.0, 1.0]) if mirror else mat,
                    mirror_enabled=not mirror,
                ),
            )
            self.static.draw()
            self.move.draw()
            c.enable(gl.BLEND)
            fb.depth_mask = False
            self.alpha.draw()
            fb.depth_mask = True
            c.disable(gl.BLEND)
        self.image.use(3)
        self.out.use()
        c.disable(gl.DEPTH_TEST)
        inputs(self.screen, opts)
        inputs(self.screen, dict(clock=clock))
        self.full.render(vertices=3)
        b = self.out.read(components=3, alignment=1)
        return np.frombuffer(b, dtype=np.uint8).reshape(self.h, self.w, 3)[::-1].copy()

    def close(self):
        self.c.release()
