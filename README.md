# 🤖 Oscar - Autonomous Search Bot

Oscar is a small autonomous search robot that explores a room it has **never seen**, with **no map**, and reports where the casualty is. This repo contains the full software brain as a simulator - it runs entirely on your laptop, no hardware needed.

Inspired by the "log is the map" idea from search-and-rescue robotics.

## How it works

```
 camera cone  ──▶  perception  ──▶   log.jsonl   ──▶  planner  ──▶  move / turn
 (90°, LOS)        (Gemini VLM        (the map is        (frontier
                    or heuristic)      written text)      BFS)
```

- **No map.** Oscar only knows what its 90° camera cone has actually seen, and walls block its view (line-of-sight raycasting).
- **The log is the map.** Every sighting and decision is appended to `runs/<timestamp>/log.jsonl`. The planner works from that written record.
- **Stop, think, go.** The robot is still while it decides, then makes one short move. It never drives blind.
- **Frontier exploration.** The planner runs BFS over known-free cells to the nearest frontier (edge of knowledge) and follows that path.
- **Vision step.** With a Gemini API key, each camera view is sent to a vision-language model that answers with strict JSON (`target_visible`, direction, distance, obstacle). Without a key, a heuristic engine reads the same ASCII view.
- **Safety first.** The motor starts locked, every move is collision-checked, and a stuck detector forces a re-orientation after 12 steps without new discoveries.

## Quick start

```bash
pip install -r requirements.txt   # flask (dashboard) - the simulator itself is stdlib only
cp .env.example .env             # optional: add GEMINI_API_KEY
python -m oscar --scene rooms/room1.json
```

The CLI prints the live search and a final report, and saves `log.jsonl` + `report.json` under `runs/`.

### Live dashboard

```bash
python dashboard/app.py
# open http://localhost:5050 and press "Start search"
```

The dashboard draws the room as Oscar discovers it: seen floor, discovered walls, the live camera cone, and the casualty once found.

## CLI options

```
python -m oscar --scene rooms/room2.json --steps 400 --seed 3
```

| Option | Meaning |
| --- | --- |
| `--scene` | scene JSON (default `rooms/room1.json`) |
| `--steps` | maximum steps before timeout |
| `--seed` | random seed for reproducible runs |
| `--run-dir` | where to save logs (default `runs/<timestamp>`) |
| `--quiet` | only print the final report |

## Scenes

Scenes are plain JSON: room size, start pose, hidden target, and wall rectangles.

```json
{
  "name": "Office floor",
  "width": 26,
  "height": 16,
  "start": [2, 2, 0],
  "target": [22, 12],
  "wall_rects": [[8, 0, 1, 10], [12, 10, 10, 1]]
}
```

`start` is `[x, y, heading]` with heading `0=east, 1=north, 2=west, 3=south`.

## Project layout

```
oscar/
├── oscar/
│   ├── world.py        # room grid, walls, line-of-sight
│   ├── robot.py        # pose, motor lock, collision-checked moves, camera cone
│   ├── perception.py   # ASCII camera view + Gemini/heuristic decision
│   ├── logbook.py      # append-only JSONL log (the map)
│   ├── planner.py      # frontier BFS over known cells
│   ├── navigator.py    # the stop-think-go loop + reports
│   ├── gemini.py       # Gemini REST client (stdlib)
│   └── __main__.py     # CLI
├── dashboard/          # Flask live view
├── rooms/              # sample scenes
├── tests/              # pytest suite
└── runs/               # saved logs (gitignored)
```

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

## Licence

MIT
