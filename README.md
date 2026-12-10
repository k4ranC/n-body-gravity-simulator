# n-body-gravity-simulator

A real-time gravitational N-body simulator written in Python using Pygame. Physics are computed with a Barnes-Hut quadtree for O(n log n) performance, and integration uses a two-pass Leapfrog scheme for stability.

## Features

- Barnes-Hut quadtree for efficient force approximation
- Two built-in presets: Solar System and Black Hole system
- Inelastic body merging and black hole absorption
- Orbital trail rendering with configurable length
- Camera pan/zoom and body-follow mode
- On-screen HUD with simulation controls

## Requirements

```
pip install -r requirements.txt
```

## Running

```
python src/main.py
```

## Controls

| Key | Action |
|-----|--------|
| `Space` | Pause / Resume |
| `=` / `-` | Speed up / slow down simulation |
| `1` | Load Solar System preset |
| `2` | Load Black Hole preset |
| `R` | Reset current preset |
| `Tab` | Cycle selected body |
| `F` | Toggle follow selected body |
| Mouse drag | Pan camera |
| Scroll wheel | Zoom in / out |

## Lab: experiments behind the blog post

This repo is the Python reference for the interactive write-up [From two stars to a million: building the Milky Way](https://github.com/k4ranC/galaxy-blog), where the same physics runs in the browser (CPU and WebGPU).

`src/lab/` holds a vectorised numpy engine and the galaxy model:

- `engine.py`: softened direct summation and three integrators (Euler, semi-implicit Euler, leapfrog)
- `galaxy_model.py`: the Milky Way model (exponential disk, Hernquist bulge, Plummer dark matter halo) and a fit of the halo to the measured rotation curve of [Eilers et al. 2019](https://arxiv.org/abs/1810.09466)
- `figures.py`: regenerates the figures in `figures/`

```
python src/lab/figures.py
```

| Figure | What it shows |
| --- | --- |
| ![energy drift](figures/energy_drift.png) | Euler gains 64% energy in 10 orbits at dt = 0.05; leapfrog stays below 0.0001% |
| ![rotation curve](figures/rotation_curve.png) | Visible matter alone can't reach the measured speeds; a halo of scale 12 kpc fits to within 5 km/s |
| ![scaling](figures/scaling.png) | Cost per force calculation for numpy direct summation and the pure-Python tree |

## Tests

```
python -m pytest
```

Kepler's third law, energy conservation (Euler vs leapfrog), momentum conservation, Barnes-Hut accuracy against direct summation, coincident bodies, and force reuse between steps.
