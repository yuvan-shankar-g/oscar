import json

# Heading index -> (dx, dy). 0 = east, 1 = north, 2 = west, 3 = south.
ORTHO = ((1, 0), (0, 1), (-1, 0), (0, -1))
HEADING_NAMES = ("EAST", "NORTH", "WEST", "SOUTH")


class World:
    """A rectangular room on a grid: walls, one hidden target, a start pose."""

    def __init__(self, width, height, walls, target, start, name="scene"):
        self.width = width
        self.height = height
        self.walls = set(map(tuple, walls))
        self.target = tuple(target)
        self.start = tuple(start)  # (x, y, heading)
        self.name = name

    @classmethod
    def from_file(cls, path):
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        walls = set()
        for x, y, w, h in data.get("wall_rects", []):
            for cx in range(x, x + w):
                for cy in range(y, y + h):
                    walls.add((cx, cy))
        return cls(
            data["width"],
            data["height"],
            walls,
            data["target"],
            data["start"],
            name=data.get("name", path),
        )

    def inside(self, cell):
        x, y = cell
        return 0 <= x < self.width and 0 <= y < self.height

    def is_blocked(self, cell):
        return (not self.inside(cell)) or cell in self.walls

    def free_count(self):
        total = self.width * self.height
        return total - len([c for c in self.walls if self.inside(c)])

    def line_of_sight(self, a, b):
        """True when no wall cell strictly between a and b blocks the view.

        The destination itself may be a wall - you can see a wall you are
        looking at, it just blocks anything behind it.
        """
        x0, y0 = a
        x1, y1 = b
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        x, y = x0, y0
        while True:
            if (x, y) != a and (x, y) != b and self.is_blocked((x, y)):
                return False
            if (x, y) == (x1, y1):
                return True
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy
