"""Learning curves and area under the learning curve (ALC)"""

import json
import sys
from collections import defaultdict
from pathlib import Path

RESULTS_FILE = Path(__file__).resolve().parent / "results" / "results.jsonl"

def alc(points: list[tuple[int, float]]) -> float:
    """Average test score over the curve; points are (answers_used, score) pairs."""
    points = sorted(points)
    area = 0.0
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        area += (x2 - x1) * (y1 + y2) / 2  # trapezoid between two rounds
    width = points[-1][0] - points[0][0]
    return area / width

def load_curves(path: Path = RESULTS_FILE) -> dict:
    """Return the (answers_used, score) points for each (strategy, repeat)."""
    curves = defaultdict(list)
    for line in path.read_text().splitlines():
        record = json.loads(line)
        key = (record["strategy"], record["repeat"])
        curves[key].append((record["answers_used"], record["score"]))
    return dict(curves)

def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else RESULTS_FILE
    for (strategy, repeat), points in sorted(load_curves(path).items()):
        print(f"{strategy} rep{repeat}: ALC {alc(points):.3f} over {len(points)} points")

if __name__ == "__main__":
    main()