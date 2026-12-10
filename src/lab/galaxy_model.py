"""The Milky Way model used in the blog, and the fit of its dark matter halo
to the measured rotation curve.

Units: kpc, km/s, 1e10 solar masses, so G = 43009.1 and one time unit is
977.8 million years.

Measured curve: Eilers, Hogg, Rix & Ness (2019), ApJ 871, 120, a straight
line fit v_c(R) = 229.0 - 1.7 (R - 8.122) km/s between 5 and 25 kpc.
"""

import numpy as np

G = 43009.1
R_SUN = 8.122

DISK_MASS = 5.0  # 1e10 Msun
DISK_SCALE = 2.6  # kpc


def eilers_curve(R):
    return 229.0 - 1.7 * (np.asarray(R) - R_SUN)


def v_bulge(R, M, a):
    """Hernquist sphere: v^2 = G M r / (r + a)^2"""
    return np.sqrt(G * M * R / (R + a) ** 2)


def v_halo(R, M, a):
    """Plummer sphere: v^2 = G M r^2 / (r^2 + a^2)^(3/2)"""
    return np.sqrt(G * M * R ** 2 / (R ** 2 + a ** 2) ** 1.5)


def v_disk(R, M=DISK_MASS, Rd=DISK_SCALE, n=200_000, eps=0.7, seed=1):
    """Rotation speed of a thin exponential disk, measured numerically the
    same way the simulation does: sample stars, put them on a grid, and sum
    the softened pull towards the centre at each radius."""
    rng = np.random.default_rng(seed)
    r = -Rd * np.log(rng.random(n) * rng.random(n))
    r = r[r < 22]
    phi = rng.uniform(0, 2 * np.pi, len(r))
    x, y = r * np.cos(phi), r * np.sin(phi)
    L = 2 * (np.max(R) + 2)
    cells = int(np.ceil(L / eps))
    H, xe, ye = np.histogram2d(x, y, bins=cells, range=[[-L / 2, L / 2], [-L / 2, L / 2]])
    H *= M / len(r)
    cx = 0.5 * (xe[1:] + xe[:-1])
    cy = 0.5 * (ye[1:] + ye[:-1])
    X, Y = np.meshgrid(cx, cy, indexing="ij")
    mask = H > 0
    mx, my, mm = X[mask], Y[mask], H[mask]
    h = L / cells
    out = []
    for Ri in np.atleast_1d(R):
        acc = 0.0
        for th in np.linspace(0, 2 * np.pi, 8, endpoint=False):
            px, py = Ri * np.cos(th), Ri * np.sin(th)
            dx, dy = mx - px, my - py
            d2 = dx * dx + dy * dy + h * h
            # inward component of the pull
            acc += G * (mm * (-(dx * px + dy * py) / Ri) / d2 ** 1.5).sum()
        out.append(np.sqrt(max(0.0, Ri * acc / 8)))
    return np.array(out)


def fit_halo(scales=(6, 8, 10, 12, 14, 16), bulge_masses=(1.0, 1.5, 2.0), bulge_scale=0.6):
    """Grid search over halo scale and bulge mass. For each pair the halo mass
    is fixed so that v_c(R_sun) = 229 km/s; the best pair minimises the rms
    difference from the measured curve between 5 and 22 kpc."""
    R = np.arange(5.0, 22.01, 0.5)
    vd = v_disk(R)
    vd_sun = v_disk([R_SUN])[0]
    best = None
    for a in scales:
        for Mb in bulge_masses:
            need = 229.0 ** 2 - vd_sun ** 2 - v_bulge(R_SUN, Mb, bulge_scale) ** 2
            Mh = need / v_halo(R_SUN, 1.0, a) ** 2
            vc = np.sqrt(vd ** 2 + v_bulge(R, Mb, bulge_scale) ** 2 + v_halo(R, Mh, a) ** 2)
            rms = np.sqrt(np.mean((vc - eilers_curve(R)) ** 2))
            if best is None or rms < best["rms"]:
                best = dict(halo_scale=a, halo_mass=Mh, bulge_mass=Mb, rms=rms)
    return best
