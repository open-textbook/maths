"""A three-dimensional drawing of the four-corner model, for the S track.

The mechanism comes from the committed kernel; the body, the wheels, the pushrods and the
rockers are drawn around it. Nothing here computes a number the kernel did not: the rocker
angle is the circle intersection a rigid pushrod and a rotating rocker define, and the readout
names the points the kernel wrote. The panels are filled and depth-sorted, so the near side of
the car hides the far side.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Mapping, Sequence

import numpy as np

CORNERS = ("fr", "fl", "rr", "rl")
FRONT = ("fr", "fl")
TYRE = 0.36
WHEEL_HALF_WIDTH = 0.16

# (y, x0, x1, z0, z1): a cross-section of the body at station y, from x0 to x1.
BODY_SECTIONS = (
    (2.10, -0.08, 0.08, 0.10, 0.16),
    (1.90, -0.12, 0.12, 0.07, 0.22),
    (1.62, -0.18, 0.18, 0.06, 0.34),
    (1.45, -0.22, 0.22, 0.06, 0.46),
    (1.05, -0.27, 0.27, 0.05, 0.56),
    (0.60, -0.30, 0.30, 0.05, 0.62),
    (0.10, -0.32, 0.32, 0.05, 0.60),
    (-0.40, -0.30, 0.30, 0.05, 0.54),
    (-0.95, -0.22, 0.22, 0.05, 0.42),
    (-1.45, -0.15, 0.15, 0.05, 0.30),
    (-1.70, -0.10, 0.10, 0.05, 0.22),
)
POD_SECTIONS = (
    (0.55, 0.28, 0.50, 0.06, 0.28),
    (0.20, 0.30, 0.56, 0.06, 0.34),
    (-0.35, 0.28, 0.50, 0.06, 0.30),
    (-0.78, 0.24, 0.40, 0.06, 0.24),
)
AIRBOX_SECTIONS = (
    (0.32, -0.10, 0.10, 0.58, 0.70),
    (0.12, -0.14, 0.14, 0.56, 0.78),
)


def _loft(sections: Sequence[Sequence[float]]) -> list[tuple]:
    faces = []
    for left, right in zip(sections, sections[1:]):
        y0, a0, b0, z0, d0 = left
        y1, a1, b1, z1, d1 = right
        faces += [
            ((a0, y0, d0), (b0, y0, d0), (b1, y1, d1), (a1, y1, d1)),
            ((a0, y0, z0), (b0, y0, z0), (b1, y1, z1), (a1, y1, z1)),
            ((a0, y0, z0), (a0, y0, d0), (a1, y1, d1), (a1, y1, z1)),
            ((b0, y0, z0), (b0, y0, d0), (b1, y1, d1), (b1, y1, z1)),
        ]
    for y, a, b, z0, z1 in (sections[0], sections[-1]):
        faces.append(((a, y, z0), (b, y, z0), (b, y, z1), (a, y, z1)))
    return faces


def _body_faces() -> tuple:
    faces = _loft(BODY_SECTIONS)
    faces += _loft(POD_SECTIONS)
    faces += _loft(tuple((y, -b, -a, z0, z1) for y, a, b, z0, z1 in POD_SECTIONS))
    faces += _loft(AIRBOX_SECTIONS)
    faces += [
        ((-0.85, 1.92, 0.07), (0.85, 1.92, 0.07), (0.85, 2.10, 0.07), (-0.85, 2.10, 0.07)),
        ((-0.85, 1.92, 0.07), (-0.85, 1.92, 0.25), (-0.85, 2.10, 0.25), (-0.85, 2.10, 0.07)),
        ((0.85, 1.92, 0.07), (0.85, 1.92, 0.25), (0.85, 2.10, 0.25), (0.85, 2.10, 0.07)),
        ((-0.50, -1.78, 0.82), (0.50, -1.78, 0.82), (0.50, -1.92, 0.82), (-0.50, -1.92, 0.82)),
        ((-0.50, -1.78, 0.62), (-0.50, -1.78, 0.98), (-0.50, -1.92, 0.98), (-0.50, -1.92, 0.62)),
        ((0.50, -1.78, 0.62), (0.50, -1.78, 0.98), (0.50, -1.92, 0.98), (0.50, -1.92, 0.62)),
        ((-0.55, 1.45, 0.04), (0.55, 1.45, 0.04), (0.55, -1.45, 0.04), (-0.55, -1.45, 0.04)),
    ]
    return tuple(faces)


FACES = _body_faces()
HALO = (
    ((0.0, 0.62, 0.66), (0.0, 0.72, 0.86)),
    ((0.0, 0.72, 0.86), (0.0, 0.30, 0.86)),
    ((0.0, 0.30, 0.86), (0.0, 0.20, 0.64)),
)
ROCKER = {
    "fr": ((0.22, 1.50, 0.62), 0.085, (0.22, 1.56, 0.68), (0.72, 1.72, 0.10)),
    "fl": ((-0.22, 1.50, 0.62), 0.085, (-0.22, 1.56, 0.68), (-0.72, 1.72, 0.10)),
    "rr": ((0.22, -1.50, 0.62), 0.085, (0.22, -1.56, 0.68), (0.72, -1.84, 0.10)),
    "rl": ((-0.22, -1.50, 0.62), 0.085, (-0.22, -1.56, 0.68), (-0.72, -1.84, 0.10)),
}
SPRING_TOP = {"fr": (0.10, 1.44, 0.80), "fl": (-0.10, 1.44, 0.80),
              "rr": (0.10, -1.44, 0.80), "rl": (-0.10, -1.44, 0.80)}

@dataclass(frozen=True)
class Camera:
    yaw: float
    pitch: float
    width: int
    height: int
    scale: float
    centre: np.ndarray
    ox: float
    oy: float


def _rotate(points: np.ndarray, yaw: float, pitch: float) -> np.ndarray:
    c, s = math.cos(yaw), math.sin(yaw)
    x = c * points[:, 0] - s * points[:, 1]
    y = s * points[:, 0] + c * points[:, 1]
    c, s = math.cos(pitch), math.sin(pitch)
    y, z = c * y - s * points[:, 2], s * y + c * points[:, 2]
    return np.column_stack([x, y, z])


def camera(points: np.ndarray, width: int, height: int, yaw: float, pitch: float) -> Camera:
    centre = points.mean(axis=0)
    turned = _rotate(points - centre, yaw, pitch)
    span_x = max(float(np.ptp(turned[:, 0])), 0.1)
    span_z = max(float(np.ptp(turned[:, 2])), 0.1)
    scale = min((width - 60) / span_x, (height - 60) / span_z)
    return Camera(yaw, pitch, width, height, scale, centre, width / 2, height / 2)


def project(points: np.ndarray, cam: Camera) -> tuple[np.ndarray, np.ndarray]:
    turned = _rotate(np.atleast_2d(points) - cam.centre, cam.yaw, cam.pitch)
    screen = np.column_stack([cam.ox + cam.scale * turned[:, 0],
                              cam.oy - cam.scale * turned[:, 2]])
    return screen, turned[:, 1]


def _chain(points: Sequence[Sequence[float]], cam: Camera, style: str) -> str:
    screen, depth = project(np.asarray(points, dtype=float), cam)
    path = " ".join(f"{x:.1f},{y:.1f}" for x, y in screen)
    return f'<polyline points="{path}" fill="none" {style} stroke-linejoin="round" stroke-linecap="round"/>'



def _face(points: Sequence[Sequence[float]], cam: Camera, fill: float,
          stroke: float = 0.34) -> tuple[float, str]:
    screen, depth = project(np.asarray(points, dtype=float), cam)
    path = " ".join(f"{x:.1f},{y:.1f}" for x, y in screen)
    return (
        float(depth.mean()),
        f'<polygon points="{path}" fill="currentColor" fill-opacity="{fill}" '
        f'stroke="currentColor" stroke-opacity="{stroke}" stroke-width="0.9" stroke-linejoin="round"/>',
    )


def _wheel_faces(world, corner: str, steps: int = 18) -> list[tuple]:
    wc, wco = world[f"wc-{corner}"], world[f"wco-{corner}"]
    radius = max(float(wc[2] - world[f"patch-{corner}"][2]), 0.20)
    n = wco - wc
    n = n / np.linalg.norm(n)
    helper = np.array([0.0, 0.0, 1.0]) if abs(n[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    u = np.cross(n, helper); u /= np.linalg.norm(u)
    v = np.cross(n, u)
    angles = np.linspace(0, 2 * math.pi, steps + 1)

    def ring(offset, radius):
        return [wc + n * offset + radius * (math.cos(a) * u + math.sin(a) * v) for a in angles[:-1]]

    inner, outer = ring(-WHEEL_HALF_WIDTH, radius), ring(WHEEL_HALF_WIDTH, radius)
    faces = [
        (tuple(inner[i]), tuple(outer[i]), tuple(outer[(i + 1) % steps]), tuple(inner[(i + 1) % steps]))
        for i in range(steps)
    ]
    faces += [tuple(inner), tuple(outer)]
    for offset in (-WHEEL_HALF_WIDTH - 0.003, WHEEL_HALF_WIDTH + 0.003):
        faces.append(tuple(ring(offset, 0.21)))
    return faces


def _ground(world, corner, cam):
    p = world[f"patch-{corner}"]
    quad = [p + [-0.22, -0.28, 0], p + [0.22, -0.28, 0], p + [0.22, 0.28, 0], p + [-0.22, 0.28, 0]]
    screen, depth = project(np.asarray(quad), cam)
    path = " ".join(f"{x:.1f},{y:.1f}" for x, y in screen)
    return f'<polygon points="{path}" fill="currentColor" fill-opacity="0.04" stroke="currentColor" stroke-opacity="0.18" stroke-width="0.8"/>'


def _pushrod(world, corner, cam):
    pivot, radius, design, anchor0 = ROCKER[corner]
    pivot = np.asarray(pivot); design = np.asarray(design); anchor0 = np.asarray(anchor0)
    anchor = world[f"lbj-{corner}"] if corner in FRONT else world[f"lf-bj-{corner}"]
    length3d = float(np.linalg.norm(design - anchor0))
    dx = float(anchor[0] - pivot[0])
    if length3d <= abs(dx):
        return _chain([anchor, pivot], cam, 'stroke="currentColor" opacity="0.55" stroke-width="1.4"'), None
    length = math.sqrt(length3d**2 - dx**2)
    d = anchor - pivot
    dy, dz = d[1], d[2]
    dist = math.hypot(dy, dz)
    if dist > radius + length or dist < abs(radius - length) or dist == 0:
        return _chain([anchor, pivot], cam, 'stroke="currentColor" opacity="0.55" stroke-width="1.4"'), None
    a = (radius**2 - length**2 + dist**2) / (2 * dist)
    h = math.sqrt(max(radius**2 - a**2, 0.0))
    my, mz = pivot[1] + a * dy / dist, pivot[2] + a * dz / dist
    ends = [(my - h * dz / dist, mz + h * dy / dist), (my + h * dz / dist, mz - h * dy / dist)]
    ey, ez = min(ends, key=lambda e: (e[0] - design[1]) ** 2 + (e[1] - design[2]) ** 2)
    end = np.array([pivot[0], ey, ez])
    angle = math.atan2(end[2] - pivot[2], end[1] - pivot[1])
    a0 = math.atan2(design[2] - pivot[2], design[1] - pivot[1])
    c, s = math.cos(angle - a0), math.sin(angle - a0)
    sign = 1.0 if corner in FRONT else -1.0
    spr = np.array([0.0, -0.05 * sign, 0.08])
    spring = pivot + np.array([0.0, c * spr[1] - s * spr[2], s * spr[1] + c * spr[2]])
    parts = [
        _chain([anchor, end], cam, 'stroke="currentColor" opacity="0.6" stroke-width="1.4"'),
        _chain([pivot, end], cam, 'stroke="currentColor" opacity="0.8" stroke-width="2"'),
        _chain([pivot, spring], cam, 'stroke="currentColor" opacity="0.45" stroke-width="1.1"'),
    ]
    top = np.asarray(SPRING_TOP[corner]); steps = 7
    coil = [spring + (top - spring) * (i / steps) + (0.02 if i % 2 else -0.02) * np.array([0.0, 1.0, 0.0]) for i in range(steps + 1)]
    parts.append(_chain(coil, cam, 'stroke="currentColor" opacity="0.3" stroke-width="0.9"'))
    return "".join(parts), end


def _corner(world, corner, cam):
    parts = []
    if corner in FRONT:
        for arm, inner in (("lca", ("lcaf", "lcar")), ("uca", ("ucaf", "ucar"))):
            a, b = world[f"{inner[0]}-{corner}"], world[f"{inner[1]}-{corner}"]
            out = world[f"{'lbj' if arm == 'lca' else 'ubj'}-{corner}"]
            parts += [_chain([a, b], cam, 'stroke="currentColor" opacity="0.4" stroke-width="1"'),
                      _chain([a, out, b], cam, 'stroke="currentColor" opacity="0.45" stroke-width="1.1"')]
        parts.append(_chain([world[f"rack-{'r' if corner == 'fr' else 'l'}"] , world[f"tro-{corner}"]],
                            cam, 'stroke="currentColor" opacity="0.55" stroke-width="1.3"'))
        lower, upper = world[f"lbj-{corner}"], world[f"ubj-{corner}"]
    else:
        for leg in ("lf", "lr", "uf", "ur"):
            parts.append(_chain([world[f"{leg}-{corner}"], world[f"{leg}-bj-{corner}"]],
                                cam, 'stroke="currentColor" opacity="0.55" stroke-width="1.4"'))
        parts.append(_chain([world[f"tri-{corner}"], world[f"tro-{corner}"]],
                            cam, 'stroke="currentColor" opacity="0.55" stroke-width="1.3"'))
        lower, upper = world[f"lf-bj-{corner}"], world[f"uf-bj-{corner}"]
        parts.append(_chain([world[f"lf-bj-{corner}"], world[f"lr-bj-{corner}"],
                             world[f"ur-bj-{corner}"], world[f"uf-bj-{corner}"]],
                            cam, 'stroke="currentColor" opacity="0.3" stroke-width="0.9"'))
    wc, wco = world[f"wc-{corner}"], world[f"wco-{corner}"]
    parts += [_chain([lower, upper], cam, 'stroke="currentColor" opacity="0.6" stroke-width="1.4"'),
              _chain([lower, wc, upper], cam, 'stroke="currentColor" opacity="0.8" stroke-width="1.6"'),
              _chain([wc, wco], cam, 'stroke="currentColor" opacity="0.55" stroke-width="1.4"')]
    push, _ = _pushrod(world, corner, cam)
    parts.append(push)
    return "".join(parts)


def svg(world: Mapping[str, np.ndarray], *, width: int = 760, height: int = 430,
        yaw: float = -0.62, pitch: float = 0.42) -> str:
    wheels = {corner: _wheel_faces(world, corner) for corner in CORNERS}
    wheel_points = [p for corner in CORNERS for face in wheels[corner] for p in face]
    static = [p for face in FACES for p in face]
    cam = camera(np.vstack([np.asarray(static), np.asarray(wheel_points)]), width, height, yaw, pitch)
    draw = [_face(face, cam, 0.07, 0.30) for face in FACES]
    for corner in CORNERS:
        draw += [_face(face, cam, 0.15, 0.22) for face in wheels[corner]]
    draw.sort(key=lambda item: -item[0])
    body = "".join(html for _, html in draw)
    ground = "".join(_ground(world, c, cam) for c in CORNERS)
    lines = "".join(_corner(world, c, cam) for c in CORNERS)
    lines += "".join(_chain([a, b], cam, 'stroke="currentColor" opacity="0.45" stroke-width="1.8"') for a, b in HALO)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
            f'role="img" aria-label="Four-corner suspension on a single-seater, seen from above and to one side">'
            + ground + body + lines + "</svg>")


def drive(heave: float, roll: float, pitch: float, steer: float) -> dict[str, float]:
    """Four road heights in metres from body inputs, plus the rack travel in metres.

    `heave` lifts every road, `roll` lifts the left roads over the right and `pitch` lifts the
    front over the rear, so a positive roll drops the right-hand side of the car.
    """
    return {
        "road-fr": heave + pitch / 2 - roll / 2,
        "road-fl": heave + pitch / 2 + roll / 2,
        "road-rr": heave - pitch / 2 - roll / 2,
        "road-rl": heave - pitch / 2 + roll / 2,
        "steer": steer,
    }


def measure(world: Mapping[str, np.ndarray], design: Mapping[str, np.ndarray]) -> list[dict]:
    rows = []
    for c in CORNERS:
        axle = world[f"wco-{c}"] - world[f"wc-{c}"]
        axle = axle / np.linalg.norm(axle)
        base = design[f"wco-{c}"] - design[f"wc-{c}"]
        base = base / np.linalg.norm(base)
        camber = math.degrees(math.asin(float(np.clip(-axle[2], -1, 1))))
        toe = math.degrees(math.atan2(base[0] * axle[1] - base[1] * axle[0],
                                      base[0] * axle[0] + base[1] * axle[1]))
        rows.append({
            "corner": c,
            "road": float(world[f"patch-{c}"][2] - design[f"patch-{c}"][2]),
            "travel": float(world[f"wc-{c}"][2] - design[f"wc-{c}"][2]),
            "camber": camber,
            "toe": toe,
        })
    return rows


def yawed(world: Mapping[str, np.ndarray], angle: float) -> dict[str, np.ndarray]:
    """Every point rotated rigidly about the vertical through the origin: yaw changes no link."""
    c, s = math.cos(angle), math.sin(angle)
    return {name: np.array([c * p[0] - s * p[1], s * p[0] + c * p[1], p[2]]) for name, p in world.items()}


def tyre_numbers(kernel, stiffness: float) -> list[float]:
    """The kernel's number slots with every tyre compliance set from N/mm."""
    values = list(kernel.manifest["default_numbers"])
    for index, number in enumerate(kernel.manifest["numbers"]):
        if number["kind"] == "compliance":
            values[index] = 1.0e-3 / stiffness
    return values


def spring_frame(tyre_kernel, stiffness: float, load: float = 3000.0):
    """Model B: the compliance is data, and the load chooses the compression."""
    tyre_kernel.geometry(numbers=tyre_numbers(tyre_kernel, stiffness))
    tyre_kernel.set_loads([[0.0, 0.0, -load]] * 4)
    frame = tyre_kernel.solve({"steer": 0.0}, reset=True)
    return frame, -load / (stiffness * 1000.0)
