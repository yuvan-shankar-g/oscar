from .gemini import generate, parse_json

CELL_CM = 50

SYSTEM = (
    "You are the eyes of a small search-and-rescue robot. You receive an ASCII camera view "
    "and must answer with strict JSON only. Never invent a casualty that is not in the view."
)

PROMPT = """Camera view of the room. Legend: O = robot, T = possible casualty, # = wall, . = free floor.
The robot faces {heading} and is at the center-bottom of its own view.

{ascii}

Reply with strict JSON:
{{
  "target_visible": true/false,
  "target_direction": "left" | "center" | "right" | null,
  "target_distance_cm": integer or null,
  "obstacle_ahead": true/false,
  "note": "one short sentence about what you see"
}}"""


def render_view(robot, visible):
    """ASCII window around everything currently visible plus the robot."""
    cells = set(visible)
    min_x = min([robot.x] + [c[0] for c in cells])
    max_x = max([robot.x] + [c[0] for c in cells])
    min_y = min([robot.y] + [c[1] for c in cells])
    max_y = max([robot.y] + [c[1] for c in cells])

    lines = []
    for y in range(max_y, min_y - 1, -1):
        row = []
        for x in range(min_x, max_x + 1):
            if (x, y) == (robot.x, robot.y):
                row.append("O")
            elif (x, y) in cells:
                if (x, y) == robot.world.target:
                    row.append("T")
                elif robot.world.is_blocked((x, y)):
                    row.append("#")
                else:
                    row.append(".")
            else:
                row.append(" ")
        lines.append("".join(row))

    return {
        "ascii": "\n".join(lines),
        "heading": robot.heading_name(),
        "pos": list(robot.cell),
    }


def offline_decide(view, rng):
    """Heuristic fallback used when no Gemini key is configured."""
    ascii_text = view["ascii"]
    visible = "T" in ascii_text
    obstacle = "#" in ascii_text
    return {
        "target_visible": visible,
        "target_direction": "center" if visible else None,
        "target_distance_cm": (rng.randint(2, 6) * CELL_CM + rng.choice([-15, 0, 10])) if visible else None,
        "obstacle_ahead": obstacle,
        "note": "heuristic perception (no API key configured)",
        "source": "offline",
    }


def ai_decide(api_key, view, rng):
    """Ask Gemini to read the view; fall back to heuristics on any failure."""
    if not api_key:
        return offline_decide(view, rng)
    try:
        text = generate(
            api_key,
            PROMPT.format(heading=view["heading"], ascii=view["ascii"]),
            system=SYSTEM,
        )
        data = parse_json(text)
        if not isinstance(data, dict) or "target_visible" not in data:
            return offline_decide(view, rng)
        data["source"] = "ai"
        return data
    except Exception:
        return offline_decide(view, rng)
