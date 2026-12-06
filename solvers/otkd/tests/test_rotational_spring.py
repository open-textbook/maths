"""A rotational compliance is in rad/(N·m): its spring has stiffness `1/c` at small angles."""

from __future__ import annotations

import numpy as np
import pytest

import open_textbook.otkd as otkd
from open_textbook.otkd.problem.compile import Problem
from tests.helpers import add_rotational_spring, build

COMPLIANCE = 1.0e-3


@pytest.fixture
def problem(tmp_path):
    root = add_rotational_spring(build(tmp_path, "double-wishbone-ubj", steps=3), compliance=COMPLIANCE)
    return Problem(otkd.load(root))


def _spun(problem: Problem, angle: float) -> np.ndarray:
    """The design pose with the upright turned by `angle` about the joint's own z axis."""
    g = problem.numbers()
    frame = np.array([g[problem._gkey.index(("site", "ubj", k))] for k in range(9)]).reshape(3, 3)
    q = problem.q0().copy()
    start = problem._qstart["up"] + 3
    assert np.allclose(q[start : start + 4], [1.0, 0.0, 0.0, 0.0])
    q[start : start + 4] = [np.cos(angle / 2), *(np.sin(angle / 2) * frame[:, 2])]
    return q


def _row(problem: Problem, q: np.ndarray) -> float:
    return float(problem.evaluate(q, problem.numbers(), problem.theta0())[problem.row_index["uca-up.rz"]])


def test_the_row_is_the_angle_in_radians(problem):
    assert problem.rows[problem.row_index["uca-up.rz"]].unit == "rad"
    for angle in (1e-3, -2e-3, 1e-2):
        assert _row(problem, _spun(problem, angle)) == pytest.approx(angle, rel=angle**2)


def test_the_small_angle_stiffness_is_one_over_the_compliance(problem):
    def energy(angle: float) -> float:
        return 0.5 * _row(problem, _spun(problem, angle)) ** 2 / COMPLIANCE

    h = 1e-4
    stiffness = (energy(h) - 2.0 * energy(0.0) + energy(-h)) / h**2
    assert stiffness == pytest.approx(1.0 / COMPLIANCE, rel=1e-6)


def test_the_damper_rate_is_the_angular_speed(problem):
    """`d · (J q̇)` is `d · θ̇` only if the row is the angle; with `sin(θ/2)` it would be `d θ̇ / 2`."""
    h = 1e-6
    q = _spun(problem, 0.0)
    qdot = (_spun(problem, h) - _spun(problem, -h)) / (2.0 * h)
    row = problem.row_index["uca-up.rz"]
    jac = problem.jacobian(q, problem.numbers(), problem.theta0())
    assert float(jac[row] @ qdot) == pytest.approx(1.0, rel=1e-6)
