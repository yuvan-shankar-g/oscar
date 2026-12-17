import json
import os
import random
import time

from .gemini import resolve_key
from .logbook import LogBook
from .perception import ai_decide, render_view
from .planner import Planner
from .robot import Robot


def default_run_dir(base="runs"):
    stamp = time.strftime("%Y%m%d-%H%M%S")
    return os.path.join(base, stamp)


class Simulation:
    """The Oscar brain: stop, think, go - one short move at a time.

    Each step: look around, log what was seen, decide (Gemini or the
    offline heuristic), then either turn, move one cell, or unstick.
    The room is never revealed as a whole - only what the camera cone
    can actually see, with walls blocking the view.
    """

    def __init__(self, world, api_key=None, run_dir=None, max_steps=300, seed=7, max_range=8):
        self.world = world
        sx, sy, sh = world.start
        self.robot = Robot(world, (sx, sy), sh)
        self.planner = Planner(self.robot)
        self.api_key = api_key if api_key is not None else resolve_key()
        self.max_steps = max_steps
        self.max_range = max_range
        self.rng = random.Random(seed)
        self.run_dir = run_dir or default_run_dir()
        self.log = LogBook(self.run_dir)
        self.seen = set()
        self.steps_without_discovery = 0
        self.step = 0
        self.status = "running"  # running | found | exhausted | timeout
        self.estimate = None
        self.path_taken = [self.robot.cell]
        self.robot.unlock()
        self.log.add("start", scene=world.name, pos=list(self.robot.cell), heading=self.robot.heading)

    def visible(self):
        return self.robot.visible_cells(max_range=self.max_range)

    def observe(self):
        vis = self.visible()
        new = [c for c in vis if c not in self.seen]
        self.seen.update(vis)
        self.planner.observe(vis, self.world)
        self.steps_without_discovery = 0 if new else self.steps_without_discovery + 1
        return vis, new

    def perceive(self, vis):
        view = render_view(self.robot, vis)
        return view, ai_decide(self.api_key, view, self.rng)

    def _turn_towards(self, cell):
        dx = cell[0] - self.robot.x
        dy = cell[1] - self.robot.y
        if abs(dx) >= abs(dy):
            desired = 0 if dx > 0 else 2
        else:
            desired = 1 if dy > 0 else 3
        delta = (desired - self.robot.heading) % 4
        if delta == 3:
            delta = -1
        self.robot.turn(delta)
        return desired

    def step_once(self):
        if self.status != "running":
            return self.status
        if self.step >= self.max_steps:
            self.status = "timeout"
            self.log.add("end", status=self.status, steps=self.step)
            return self.status

        self.step += 1
        vis, new = self.observe()
        view, perception = self.perceive(vis)

        self.log.add(
            "sighting",
            step=self.step,
            pos=list(self.robot.cell),
            heading=self.robot.heading_name(),
            new_cells=len(new),
            view=view["ascii"],
            perception=perception,
        )

        if perception.get("target_visible"):
            self.status = "found"
            self.estimate = {
                "direction": perception.get("target_direction"),
                "distance_cm": perception.get("target_distance_cm"),
                "source": perception.get("source"),
            }
            self.robot.lock()
            self.log.add("found", step=self.step, target=list(self.world.target), estimate=self.estimate)
            return self.status

        if self.steps_without_discovery > 12:
            self.robot.turn(self.rng.choice([1, 2, 3]))
            self.steps_without_discovery = 0
            self.log.add("decision", step=self.step, action="unstick", heading=self.robot.heading_name())
            return self.status

        plan = self.planner.plan(self.world)
        if plan["action"] == "goto" and plan["path"]:
            nxt = plan["path"][0]
            before = self.robot.heading
            desired = self._turn_towards(nxt)
            if desired != before:
                self.log.add("decision", step=self.step, action="turn", heading=self.robot.heading_name())
            elif self.robot.move_forward():
                self.path_taken.append(self.robot.cell)
                self.log.add("decision", step=self.step, action="move", pos=list(self.robot.cell))
            else:
                self.planner.known_walls.add(self.robot.front_cell())
                self.log.add("decision", step=self.step, action="blocked", front=list(self.robot.front_cell()))
        else:
            self.robot.turn(1)
            self.log.add("decision", step=self.step, action="scan", heading=self.robot.heading_name())

        if self.status == "running" and not self.planner.frontier_cells(self.world):
            self.status = "exhausted"
            self.robot.lock()
            self.log.add("end", status=self.status, steps=self.step)
        return self.status

    def report(self):
        free = self.world.free_count() or 1
        return {
            "scene": self.world.name,
            "status": self.status,
            "steps": self.step,
            "found": self.status == "found",
            "target": list(self.world.target) if self.status == "found" else None,
            "estimate": self.estimate,
            "cells_seen": len(self.seen),
            "coverage": round(min(len(self.seen) / free, 1.0), 3),
            "run_dir": self.run_dir,
        }

    def save_report(self):
        os.makedirs(self.run_dir, exist_ok=True)
        path = os.path.join(self.run_dir, "report.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(self.report(), fh, indent=2)
        return path
