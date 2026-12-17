from oscar.robot import Robot
from oscar.world import World


def make_world():
    # 6x5 room with a vertical wall at x=3
    walls = [(3, y) for y in range(5)]
    return World(6, 5, walls, target=(5, 2), start=(1, 2, 0), name="test-room")


def test_inside_bounds():
    w = make_world()
    assert w.inside((0, 0))
    assert not w.inside((6, 0))
    assert not w.inside((-1, 2))


def test_wall_blocks_line_of_sight():
    w = make_world()
    assert not w.line_of_sight((1, 2), (5, 2))


def test_clear_line_of_sight():
    w = make_world()
    assert w.line_of_sight((1, 2), (2, 2))
    # you can see the wall itself
    assert w.line_of_sight((1, 2), (3, 2))


def test_robot_cannot_walk_through_wall():
    w = make_world()
    r = Robot(w, (2, 2), 0)  # facing east, wall at (3,2)
    r.unlock()
    assert r.move_forward() is False
    assert r.cell == (2, 2)


def test_robot_motor_locked_by_default():
    w = make_world()
    r = Robot(w, (1, 1), 0)
    assert r.move_forward() is False


def test_camera_cone_only_sees_ahead():
    w = make_world()
    r = Robot(w, (1, 2), 0)  # facing east
    vis = r.visible_cells(max_range=5)
    assert (2, 2) in vis
    assert (1, 3) not in vis  # sideways
    assert (0, 2) not in vis  # behind
