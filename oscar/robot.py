from .world import ORTHO, HEADING_NAMES


class Robot:
    """A small differential-drive bot on a grid with a forward camera cone.

    Safety first: the motor starts locked and only moves when unlocked,
    and every move is collision-checked against the world.
    """

    def __init__(self, world, position, heading):
        self.world = world
        self.x, self.y = position
        self.heading = heading % 4
        self.motor_locked = True

    @property
    def cell(self):
        return (self.x, self.y)

    def heading_name(self):
        return HEADING_NAMES[self.heading]

    def direction(self):
        return ORTHO[self.heading]

    def front_cell(self):
        dx, dy = self.direction()
        return (self.x + dx, self.y + dy)

    def unlock(self):
        self.motor_locked = False

    def lock(self):
        self.motor_locked = True

    def turn(self, delta):
        """Turn by delta quarter-turns (positive = counter-clockwise)."""
        self.heading = (self.heading + delta) % 4

    def move_forward(self):
        if self.motor_locked:
            return False
        nxt = self.front_cell()
        if self.world.is_blocked(nxt):
            return False
        self.x, self.y = nxt
        return True

    def visible_cells(self, max_range=8):
        """Cells in a 90-degree cone in front of the robot with clear LOS."""
        dx, dy = self.direction()
        cells = []
        for tx in range(self.x - max_range, self.x + max_range + 1):
            for ty in range(self.y - max_range, self.y + max_range + 1):
                if (tx, ty) == (self.x, self.y):
                    continue
                vx, vy = tx - self.x, ty - self.y
                dot = vx * dx + vy * dy
                if dot <= 0:
                    continue  # behind or exactly sideways
                cross = vx * dy - vy * dx
                if abs(cross) > dot:
                    continue  # outside the 90-degree cone
                if abs(vx) + abs(vy) > max_range:
                    continue
                if not self.world.line_of_sight((self.x, self.y), (tx, ty)):
                    continue
                cells.append((tx, ty))
        return cells
