"""Make the figures and reference numbers used in the blog post.

    python src/lab/figures.py

writes PNGs to figures/.
"""

import os
import sys
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from lab.engine import STEPPERS, circular_pair, direct_accel, total_energy  # noqa: E402
from lab.galaxy_model import (  # noqa: E402
    R_SUN, eilers_curve, fit_halo, v_bulge, v_disk, v_halo,
)

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "figures")
plt.style.use("dark_background")


def energy_drift():
    dt, orbits = 0.05, 10
    steps = int(orbits * 2 * np.pi / dt)
    acc = lambda p, m: direct_accel(p, m)  # noqa: E731
    fig, ax = plt.subplots(figsize=(7, 4))
    for name, color in [("euler", "#ff7a6b"), ("symplectic", "#ffd27a"), ("leapfrog", "#8fc7ff")]:
        pos, vel, m = circular_pair()
        e0 = total_energy(pos, vel, m)
        t, err = [], []
        for k in range(steps):
            pos, vel = STEPPERS[name](pos, vel, m, dt, acc)
            t.append((k + 1) * dt / (2 * np.pi))
            err.append(100 * (total_energy(pos, vel, m) - e0) / abs(e0))
        ax.plot(t, err, color=color, label=name)
        print(f"{name:>10}: energy error after {orbits} orbits = {err[-1]:+.4f}%")
    ax.set_xlabel("orbits")
    ax.set_ylabel("energy error (%)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "energy_drift.png"), dpi=150)


def scaling():
    from barnes_hut import QuadTree
    from body import Body

    rng = np.random.default_rng(2)
    rows = []
    for n in [100, 200, 400, 800]:
        pos = rng.uniform(-500, 500, (n, 2))
        m = np.ones(n)
        t0 = time.perf_counter()
        direct_accel(pos, m, eps=5.0)
        t_direct = time.perf_counter() - t0
        bodies = [Body(1.0, p, [0, 0]) for p in pos]
        t0 = time.perf_counter()
        tree = QuadTree(0, 0, 750)
        for b in bodies:
            tree.insert(b)
        for b in bodies:
            tree.calculate_force(b, 1.0)
        t_tree = time.perf_counter() - t0
        rows.append((n, t_direct * 1e3, t_tree * 1e3))
        print(f"N={n:5d}  numpy direct {t_direct * 1e3:8.1f} ms   python tree {t_tree * 1e3:8.1f} ms")
    rows = np.array(rows)
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.loglog(rows[:, 0], rows[:, 1], "o-", color="#ff7a6b", label="direct sum (numpy)")
    ax.loglog(rows[:, 0], rows[:, 2], "o-", color="#8fc7ff", label="Barnes-Hut (pure Python)")
    ax.set_xlabel("bodies")
    ax.set_ylabel("ms per force calculation")
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "scaling.png"), dpi=150)


def rotation_curve():
    best = fit_halo()
    print("best fit:", {k: round(v, 2) for k, v in best.items()})
    R = np.linspace(0.5, 22, 120)
    vd = v_disk(R)
    vb = v_bulge(R, best["bulge_mass"], 0.6)
    vh = v_halo(R, best["halo_mass"], best["halo_scale"])
    vis = np.sqrt(vd ** 2 + vb ** 2)
    tot = np.sqrt(vis ** 2 + vh ** 2)
    fig, ax = plt.subplots(figsize=(7, 4.5))
    Re = np.linspace(5, 22, 50)
    ax.plot(Re, eilers_curve(Re), "w--", label="measured (Eilers et al. 2019)")
    ax.plot(R, vis, color="#ffd27a", label="visible matter only")
    ax.plot(R, vh, color="#c8a2ff", label="dark matter halo")
    ax.plot(R, tot, color="#8fc7ff", lw=2.5, label="total")
    ax.axvline(R_SUN, color="w", alpha=0.2)
    ax.set_xlabel("distance from the centre (kpc)")
    ax.set_ylabel("orbital speed (km/s)")
    ax.set_ylim(0, 300)
    ax.legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "rotation_curve.png"), dpi=150)
    i = np.argmin(abs(R - 20))
    print(f"at 20 kpc: visible {vis[i]:.0f} km/s, total {tot[i]:.0f} km/s, measured {eilers_curve(20):.0f} km/s")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    energy_drift()
    scaling()
    rotation_curve()
