import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from barnes_hut import QuadTree  # noqa: E402
from body import Body  # noqa: E402
from lab.engine import STEPPERS, circular_pair, direct_accel, total_energy  # noqa: E402
from lab.galaxy_model import eilers_curve  # noqa: E402
from simulator import Simulator  # noqa: E402


def run(stepper, dt=0.05, orbits=10):
    pos, vel, m = circular_pair()
    e0 = total_energy(pos, vel, m)
    for _ in range(int(orbits * 2 * np.pi / dt)):
        pos, vel = STEPPERS[stepper](pos, vel, m, dt, lambda p, mm: direct_accel(p, mm))
    return (total_energy(pos, vel, m) - e0) / abs(e0), np.linalg.norm(pos[1] - pos[0])


def test_euler_gains_energy_and_spirals_out():
    dE, r = run("euler")
    assert dE > 0.1
    assert r > 1.2


def test_leapfrog_conserves_energy():
    dE, r = run("leapfrog")
    assert abs(dE) < 1e-4
    assert abs(r - 1) < 1e-3


def test_kepler_third_law():
    pos, vel, m = circular_pair(r=2.0)
    dt, t, prev_y = 1e-3, 0.0, 0.0
    while True:
        pos, vel = STEPPERS["leapfrog"](pos, vel, m, dt, lambda p, mm: direct_accel(p, mm))
        t += dt
        if prev_y < 0 <= pos[1, 1]:
            break
        prev_y = pos[1, 1]
    expected = 2 * np.pi * np.sqrt(2.0 ** 3)
    assert abs(t - expected) / expected < 1e-3


def test_momentum_conserved():
    rng = np.random.default_rng(3)
    pos, vel, m = rng.random((50, 2)), np.zeros((50, 2)), rng.random(50) + 0.1
    for _ in range(100):
        pos, vel = STEPPERS["leapfrog"](pos, vel, m, 1e-3, lambda p, mm: direct_accel(p, mm, eps=0.01))
    assert np.allclose((m[:, None] * vel).sum(0), 0, atol=1e-10)


def test_barnes_hut_matches_direct():
    rng = np.random.default_rng(7)
    pos = rng.uniform(-100, 100, (300, 2))
    bodies = [Body(1.0, p, [0, 0]) for p in pos]
    tree = QuadTree(0, 0, 150)
    for b in bodies:
        tree.insert(b)
    tree_acc = np.array([tree.calculate_force(b, 1.0, theta=0.5, softening=5.0) for b in bodies])
    exact = direct_accel(pos, np.ones(300), eps=5.0)
    err = np.linalg.norm(tree_acc - exact, axis=1).sum() / np.linalg.norm(exact, axis=1).sum()
    # about 1% for a uniform cloud at theta = 0.5 (forces partly cancel there,
    # which makes the relative error larger than in a clumpy galaxy)
    assert err < 0.02


def test_barnes_hut_coincident_bodies():
    # used to hit Python's recursion limit
    tree = QuadTree(0, 0, 10)
    a, b = Body(1.0, [1, 1], [0, 0]), Body(1.0, [1, 1], [0, 0])
    tree.insert(a)
    tree.insert(b)
    assert np.all(np.isfinite(tree.calculate_force(a, 1.0)))


def test_simulator_reuses_forces_without_changing_results():
    def make():
        rng = np.random.default_rng(1)
        return [Body(1.0, rng.uniform(-50, 50, 2), rng.normal(0, 0.1, 2)) for _ in range(30)]

    cached = Simulator(make(), 1.0)
    fresh_bodies = make()
    for _ in range(20):
        cached.step(0.1)
        fresh = Simulator(fresh_bodies, 1.0)  # new simulator: forces recomputed every step
        fresh.step(0.1)
    for a, b in zip(cached.bodies, fresh_bodies):
        assert np.allclose(a.position, b.position)


@pytest.mark.parametrize("R,v", [(8.122, 229.0), (20.0, 229.0 - 1.7 * (20 - 8.122))])
def test_eilers_curve(R, v):
    assert eilers_curve(R) == pytest.approx(v)
