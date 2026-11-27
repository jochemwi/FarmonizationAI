"""Active-learning experiment: runs every selection strategy with the same answer budget."""

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
PLAYBOOK_DIR = ROOT / "playbooks"
RESULTS_FILE = ROOT / "results" / "results.jsonl"

STRATEGIES = ["random", "configs"]
BUDGET = 50  # expert answers per strategy
ROUNDS = 5
REPEATS = 1
K = BUDGET // ROUNDS # questions per round

def qa_playbook(strategy: str, repeat: int) -> Path:
    """Return strategy's playbook, created from the start playbook on first use."""
    path = PLAYBOOK_DIR / f"{strategy}_rep{repeat}.json"
    if not path.exists():
        PLAYBOOK_DIR.mkdir(parents=True, exist_ok=True)
        path.write_text("[]\n")
    return path

def save_result(record: dict) -> None:
    """Append one record as a line to the results file."""
    RESULTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with RESULTS_FILE.open("a") as f: # "a" makes sure crashes in later rounds do not affect earlier results
        f.write(json.dumps(record) + "\n")

def run_harness(config: str, strategy: str, round_nr: int, qa_path: Path, dry_run: bool = False) -> None:
    """Run one harmonization through make"""
    command = [
        "make", "run",
        f"CONFIG={config}",
        f"STRATEGY={strategy}",
        f"ROUND={round_nr}",
        f"QA_PLAYBOOK_FILE={qa_path}",
    ]
    if dry_run: # for testing
        command.append("-n")
    subprocess.run(command, cwd=REPO, check=True)

def main():
    for repeat in range(1, REPEATS + 1):
        for strategy in STRATEGIES:
            print(strategy, repeat, K, qa_playbook(strategy, repeat))


if __name__ == "__main__":
    main()