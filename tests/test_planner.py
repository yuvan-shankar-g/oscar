from oscar.robot import Robot
from oscar.planner import Planner
from oscar.world import World


def open_world():
    return World(8, 8, [], target=(7, 7), start=(0, 0, 0), name="open")


def test_observe_expands_known_area():
    w = open_world()
    r = Robot(w, (0, 0), 0)
    p = Planner(r)
    vis = r.visible_cells(max_range=3)
    p.observe(vis, w)
    assert len(p.known_free) > 1
    assert (0, 0) in p.known_free


def test_plan_targets_a_frontier():
    w = open_world()
    r = Robot(w, (0, 0), 0)
    p = Planner(r)
    p.observe(r.visible_cells(max_range=3), w)
    plan = p.plan(w)
    assert plan["action"] == "goto"
    assert len(plan["path"]) >= 1


def test_plan_never_walks_into_unknown():
    w = open_world()
    r = Robot(w, (0, 0), 0)
    p = Planner(r)
    p.observe(r.visible_cells(max_range=3), w)
    plan = p.plan(w)
    for cell in plan["path"]:
        assert cell in p.known_free


def test_scan_when_no_frontier_left():
    w = World(3, 3, [], target=(2, 2), start=(1, 1, 0), name="tiny")
    r = Robot(w, (1, 1), 0)
    p = Planner(r)
    # pretend the whole room is known
    p.known_free = {(x, y) for x in range(3) for y in range(3)}
    assert p.frontier_cells(w) == set()
    assert p.plan(w)["action"] == "scan"
