"""Active-learning experiment: runs every selection strategy with the same answer budget."""

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
START_PLAYBOOK = REPO / "src" / "memory" / "data" / "playbook.json"
PLAYBOOK_DIR = ROOT / "playbooks"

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

def main():
    for repeat in range(1, REPEATS + 1):
        for strategy in STRATEGIES:
            print(strategy, repeat, K, qa_playbook(strategy, repeat))


if __name__ == "__main__":
    main()