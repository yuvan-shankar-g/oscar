import os
import sys
import threading
import time

from flask import Flask, jsonify, render_template, request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from oscar.navigator import Simulation  # noqa: E402
from oscar.world import World  # noqa: E402

app = Flask(__name__)

ROOT = os.path.join(os.path.dirname(__file__), "..")
SCENES = ["rooms/room1.json", "rooms/room2.json"]

STATE = {"sim": None, "lock": threading.Lock(), "thread": None}


def _run_loop(sim, delay=0.12):
    while sim.status == "running":
        with STATE["lock"]:
            sim.step_once()
        time.sleep(delay)
    sim.save_report()


@app.get("/")
def index():
    return render_template("index.html", scenes=SCENES)


@app.post("/api/run")
def run():
    data = request.get_json(silent=True) or {}
    scene = data.get("scene") or SCENES[0]
    path = scene if os.path.isabs(scene) else os.path.join(ROOT, scene)
    world = World.from_file(path)

    with STATE["lock"]:
        if STATE["sim"] and STATE["sim"].status == "running":
            return jsonify({"error": "A run is already in progress."}), 409
        sim = Simulation(
            world,
            max_steps=int(data.get("steps", 300)),
            seed=int(data.get("seed", 7)),
            run_dir=os.path.join(ROOT, "runs", time.strftime("dash-%Y%m%d-%H%M%S")),
        )
        STATE["sim"] = sim
        thread = threading.Thread(target=_run_loop, args=(sim,), daemon=True)
        STATE["thread"] = thread
        thread.start()

    return jsonify({"ok": True, "scene": world.name})


@app.get("/api/state")
def state():
    sim = STATE["sim"]
    if not sim:
        return jsonify({"status": "idle"})

    with STATE["lock"]:
        vis = sim.visible()
        payload = {
            "status": sim.status,
            "step": sim.step,
            "pos": list(sim.robot.cell),
            "heading": sim.robot.heading,
            "seen_free": [list(c) for c in sim.planner.known_free],
            "seen_walls": [list(c) for c in sim.planner.known_walls],
            "visible": [list(c) for c in vis],
            "found": sim.status == "found",
            "target": list(sim.world.target) if sim.status == "found" else None,
            "log": sim.log.entries[-8:],
            "width": sim.world.width,
            "height": sim.world.height,
            "report": sim.report() if sim.status != "running" else None,
        }
    return jsonify(payload)


if __name__ == "__main__":
    app.run(debug=True, port=5050)
