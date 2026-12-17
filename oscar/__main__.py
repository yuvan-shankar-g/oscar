import argparse
import json

from .navigator import Simulation
from .world import World


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="oscar",
        description="Oscar - an autonomous search bot that explores a room without a map.",
    )
    parser.add_argument("--scene", default="rooms/room1.json", help="scene JSON file")
    parser.add_argument("--steps", type=int, default=300, help="maximum steps")
    parser.add_argument("--seed", type=int, default=7, help="random seed")
    parser.add_argument("--run-dir", default=None, help="where to save logs (default: runs/<timestamp>)")
    parser.add_argument("--quiet", action="store_true", help="only print the final report")
    args = parser.parse_args(argv)

    world = World.from_file(args.scene)
    sim = Simulation(world, run_dir=args.run_dir, max_steps=args.steps, seed=args.seed)

    while sim.status == "running":
        sim.step_once()
        if not args.quiet:
            print(
                f"\rstep {sim.step:3d}  pos={sim.robot.cell}  heading={sim.robot.heading_name():5s}  seen={len(sim.seen):3d}",
                end="",
                flush=True,
            )

    print()
    report = sim.report()
    sim.save_report()
    print(json.dumps(report, indent=2))
    print(f"\nlogs saved in: {sim.run_dir}")
    return 0 if report["found"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
