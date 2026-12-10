from barnes_hut import QuadTree
import numpy as np

class Simulator:
    def __init__(self, bodies, gravitational_constant=1.0):
        self.bodies = bodies
        self.G = gravitational_constant
        # Leapfrog needs the force at the start of each step, which is the
        # force we already computed at the end of the previous one. Keeping
        # it avoids building the tree twice per step.
        self.forces_valid = False

    def calculate_gravity(self):
        for body in self.bodies:
            body.force = np.zeros(2)

        positions = [b.position for b in self.bodies if b.is_active]
        if not positions:
            return

        all_pos = np.array(positions)
        max_extent = np.max(np.abs(all_pos)) * 1.5

        tree = QuadTree(cx=0, cy=0, half_size=max_extent)
        for body in self.bodies:
            if body.is_active:
                tree.insert(body)

        for body in self.bodies:
            if body.is_active:
                body.force = tree.calculate_force(body, self.G)

    def step(self, timestep):
        # Leapfrog (kick-drift-kick). The force at the start of this step is
        # the one computed at the end of the last step, so reuse it.
        if not self.forces_valid:
            self.calculate_gravity()

        for body in self.bodies:
            if body.is_active:
                body.update(timestep)

        self.calculate_gravity()
        self.forces_valid = True

        for body in self.bodies:
            if body.is_active:
                body.finalize_update(timestep)
                # Deactivate any body that has gone NaN/Inf
                if not np.all(np.isfinite(body.position)):
                    body.is_active = False
                    self.forces_valid = False

        self.handle_absorption()

    def handle_absorption(self):
        black_holes = [body for body in self.bodies if body.body_type == "black_hole"]

        for black_hole in black_holes:
            for body in self.bodies:
                if body is black_hole or not body.is_active:
                    continue

                distance = np.linalg.norm(body.position - black_hole.position)

                if distance < black_hole.radius:
                    body.is_active = False
                    # a body disappeared, so the cached forces are stale
                    self.forces_valid = False