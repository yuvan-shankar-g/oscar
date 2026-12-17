import random

from oscar.perception import offline_decide, render_view
from oscar.robot import Robot
from oscar.world import World


def test_view_marks_target_when_visible():
    w = World(6, 6, [], target=(3, 2), start=(1, 2, 0), name="t")
    r = Robot(w, (1, 2), 0)
    view = render_view(r, r.visible_cells(max_range=5))
    assert "T" in view["ascii"]
    assert "O" in view["ascii"]


def test_offline_perception_detects_target():
    w = World(6, 6, [], target=(3, 2), start=(1, 2, 0), name="t")
    r = Robot(w, (1, 2), 0)
    view = render_view(r, r.visible_cells(max_range=5))
    result = offline_decide(view, random.Random(1))
    assert result["target_visible"] is True
    assert result["source"] == "offline"


def test_offline_perception_reports_nothing_behind_wall():
    walls = [(5, y) for y in range(6)]
    w = World(8, 6, walls, target=(7, 3), start=(1, 3, 0), name="t")
    r = Robot(w, (1, 3), 0)
    view = render_view(r, r.visible_cells(max_range=8))
    result = offline_decide(view, random.Random(1))
    assert result["target_visible"] is False
