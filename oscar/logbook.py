import json
import os
import time


class LogBook:
    """Append-only JSONL log. The log is the map: everything Oscar knows
    about the room is written here and the planner can re-read it."""

    def __init__(self, run_dir):
        self.run_dir = run_dir
        os.makedirs(run_dir, exist_ok=True)
        self.path = os.path.join(run_dir, "log.jsonl")
        self.entries = []

    def add(self, kind, **fields):
        entry = {"t": round(time.time(), 3), "kind": kind, **fields}
        self.entries.append(entry)
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry) + "\n")
        return entry

    def of_kind(self, kind):
        return [e for e in self.entries if e["kind"] == kind]
