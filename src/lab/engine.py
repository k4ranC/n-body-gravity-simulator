"""Vectorised N-body engine used for experiments and as the reference for the
browser version (github.com/k4ranC/galaxy-blog).

State is plain numpy arrays: pos (N, 2), vel (N, 2), mass (N,).
"""

import numpy as np


def direct_accel(pos, mass, G=1.0, eps=0.0):
    """Softened Newtonian acceleration on every body from every other body.

    a_i = G * sum_j m_j (r_j - r_i) / (|r_j - r_i|^2 + eps^2)^(3/2)

    O(N^2) memory and time; fine up to a few thousand bodies.
    """
    d = pos[None, :, :] - pos[:, None, :]  # d[i, j] = r_j - r_i
    r2 = (d ** 2).sum(-1) + eps ** 2
    np.fill_diagonal(r2, np.inf)  # no self-force
    inv = r2 ** -1.5
    return G * (d * (mass[None, :] * inv)[..., None]).sum(1)


def euler_step(pos, vel, mass, dt, accel):
    """Explicit Euler: move with the old velocity, then update it. Gains energy."""
    a = accel(pos, mass)
    return pos + vel * dt, vel + a * dt


def symplectic_euler_step(pos, vel, mass, dt, accel):
    """Semi-implicit Euler: update the velocity first, then move with it."""
    a = accel(pos, mass)
    vel = vel + a * dt
    return pos + vel * dt, vel


def leapfrog_step(pos, vel, mass, dt, accel):
    """Kick-drift-kick leapfrog: second order, symplectic, time-reversible."""
    vel = vel + 0.5 * dt * accel(pos, mass)
    pos = pos + vel * dt
    vel = vel + 0.5 * dt * accel(pos, mass)
    return pos, vel


STEPPERS = {
    "euler": euler_step,
    "symplectic": symplectic_euler_step,
    "leapfrog": leapfrog_step,
}


def kinetic_energy(vel, mass):
    return 0.5 * (mass * (vel ** 2).sum(-1)).sum()


def potential_energy(pos, mass, G=1.0, eps=0.0):
    d = pos[None, :, :] - pos[:, None, :]
    r = np.sqrt((d ** 2).sum(-1) + eps ** 2)
    iu = np.triu_indices(len(mass), 1)
    return -G * (mass[iu[0]] * mass[iu[1]] / r[iu]).sum()


def total_energy(pos, vel, mass, G=1.0, eps=0.0):
    return kinetic_energy(vel, mass) + potential_energy(pos, mass, G, eps)


def circular_pair(r=1.0, M=1.0, m=1e-6):
    """A light body on a circular orbit of radius r around a heavy one (G = 1)."""
    pos = np.array([[0.0, 0.0], [r, 0.0]])
    vel = np.array([[0.0, 0.0], [0.0, np.sqrt(M / r)]])
    return pos, vel, np.array([M, m])
