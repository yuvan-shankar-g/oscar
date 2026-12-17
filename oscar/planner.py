from collections import deque

NEIGHBORS = ((1, 0), (-1, 0), (0, 1), (0, -1))


class Planner:
    """Frontier exploration over the cells the robot has actually seen.

    There is no map of the room in here - only the growing set of cells
    Oscar has observed, fed in from the log of sightings.
    """

    def __init__(self, robot):
        self.robot = robot
        self.known_free = {robot.cell}
        self.known_walls = set()

    def observe(self, visible_cells, world):
        for cell in visible_cells:
            if world.is_blocked(cell):
                self.known_walls.add(cell)
            else:
                self.known_free.add(cell)

    def frontier_cells(self, world):
        """Known-free cells that touch an unknown cell: the edge of knowledge."""
        frontiers = set()
        for x, y in self.known_free:
            for dx, dy in NEIGHBORS:
                n = (x + dx, y + dy)
                if world.inside(n) and n not in self.known_free and n not in self.known_walls:
                    frontiers.add((x, y))
                    break
        return frontiers

    def plan(self, world):
        """BFS to the nearest frontier. Returns {'action': 'goto', 'path': [...]}
        or {'action': 'scan'} when everything reachable is already known."""
        start = self.robot.cell
        frontiers = self.frontier_cells(world)
        if not frontiers:
            return {"action": "scan"}

        prev = {start: None}
        queue = deque([start])
        goal = None
        while queue:
            cur = queue.popleft()
            if cur in frontiers and cur != start:
                goal = cur
                break
            for dx, dy in NEIGHBORS:
                n = (cur[0] + dx, cur[1] + dy)
                if n in self.known_free and n not in prev:
                    prev[n] = cur
                    queue.append(n)

        if goal is None:
            return {"action": "scan"}

        path = []
        cur = goal
        while cur is not None and cur != start:
            path.append(cur)
            cur = prev[cur]
        path.reverse()
        return {"action": "goto", "path": path}
