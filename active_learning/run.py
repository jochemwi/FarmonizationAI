"""Active-learning experiment: runs every selection strategy with the same answer budget."""

import json
import subprocess
import random
from pathlib import Path

from strategies import random_baseline

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
PLAYBOOK_DIR = ROOT / "playbooks"
RESULTS_FILE = ROOT / "results" / "results.jsonl"
TRAIN_FILE = ROOT / "data" / "train.json"

STRATEGIES = ["random"]  # add "configs" once it has a selector
SELECTORS = {"random": random_baseline.select}
BUDGET = 50  # expert answers per strategy
ROUNDS = 5
REPEATS = 1
BASE_CONFIG = "icasa_playbook_embedding"  # config for the harness run in each round
DRY_RUN = True  # only print the make commands, run nothing
K = BUDGET // ROUNDS # questions per round

def load_pool() -> list[str]:
    """Return the ids of all training questions."""
    return [record["ID"] for record in json.loads(TRAIN_FILE.read_text())]

def qa_playbook(strategy: str, repeat: int) -> Path:
    """Return this strategy's Q&A playbook, created empty on first use."""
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

def run_harness(config: str, strategy: str, round_nr: int, qa_path: Path, dry_run: bool = False) -> Path | None:
    """Run one harmonization through make and return its archive folder (None on a dry run)."""
    command = [
        "make", "run",
        f"CONFIG={config}",
        f"STRATEGY={strategy}",
        f"ROUND={round_nr}",
        f"QA_PLAYBOOK_FILE={qa_path}",
    ]
    if dry_run:  # for testing: make only prints the commands
        command.append("-n")
    subprocess.run(command, cwd=REPO, check=True)
    if dry_run:
        return None
    archives = sorted(REPO.glob(f"runs/{config}_{strategy}_r{round_nr}_*"))
    return archives[-1]

def main():
    for repeat in range(1, REPEATS + 1):
        for strategy in STRATEGIES:
            qa_path = qa_playbook(strategy, repeat)
            pool = load_pool()
            rng = random.Random(repeat)  # same repeat, same picks
            for round_nr in range(1, ROUNDS + 1):  # rounds must run in order
                selected = SELECTORS[strategy](pool, K, rng)
                pool = [q for q in pool if q not in selected]  # never ask twice
                print(strategy, repeat, round_nr, selected)
                # later: label the selected questions
                archive = run_harness(BASE_CONFIG, strategy, round_nr, qa_path, dry_run=DRY_RUN)
                if archive is None:  # dry run: nothing to record
                    continue
                # later: fork, Assessor, Reflector
                save_result({
                    "strategy": strategy,
                    "repeat": repeat,
                    "round": round_nr,
                    "config": BASE_CONFIG,
                    "questions": selected,
                    "archive": str(archive.relative_to(REPO)),
                })


if __name__ == "__main__":
    main()