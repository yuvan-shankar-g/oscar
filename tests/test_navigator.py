from oscar.navigator import Simulation
from oscar.world import World


def test_run_terminates_and_writes_log(tmp_path):
    world = World.from_file("rooms/room1.json")
    sim = Simulation(world, api_key=None, run_dir=str(tmp_path / "run"), max_steps=200, seed=3)
    while sim.status == "running":
        sim.step_once()
    assert sim.status in {"found", "exhausted", "timeout"}
    assert (tmp_path / "run" / "log.jsonl").exists()
    report = sim.report()
    assert report["steps"] <= 200
    assert 0 <= report["coverage"] <= 1


def test_target_in_sight_is_found_immediately(tmp_path):
    # robot right next to the target, facing it
    world = World(5, 5, [], target=(2, 1), start=(1, 1, 0), name="tiny")
    sim = Simulation(world, api_key=None, run_dir=str(tmp_path / "run2"), max_steps=10, seed=1)
    sim.step_once()
    assert sim.status == "found"
    assert sim.report()["found"] is True
