"""Active-learning experiment: runs every strategy with the same answer budget."""

import json
import random
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

from active_learning.answer import score
from active_learning.strategies import random_baseline, committee, farmanizer, self_eval

ROOT = Path(__file__).resolve().parent
RESULTS_FILE = ROOT / "results" / "results.jsonl"
TRAIN_FILE = ROOT / "data" / "train.json"
TEST_FILE = ROOT / "data" / "test.json"
LESSONS_DIR = ROOT / "playbooks"

STRATEGIES = ["random"]  # "random", "committee", "farmanizer", "self_eval"
CONFIG_RUNS = []  # harness runs of the configs (Global Potato), used by committee and self_eval
SELECTORS = {"random": random_baseline.select}
BUDGET = 50  # expert answers per strategy
ROUNDS = 5
REPEATS = 1
WORKERS = 8
TEST_LIMIT = None  # None = all 178 test questions
K = BUDGET // ROUNDS  # questions per round


def save_result(record):
    RESULTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with RESULTS_FILE.open("a") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def main():
    train = {r["ID"]: r for r in json.loads(TRAIN_FILE.read_text())}
    test = json.loads(TEST_FILE.read_text())[:TEST_LIMIT]
    for repeat in range(1, REPEATS + 1):
        for strategy in STRATEGIES:
            pool = list(train)
            rng = random.Random(repeat)
            lessons = []
            if strategy == "committee":
                groups = committee.group(committee.disagreements(CONFIG_RUNS))
            if strategy == "self_eval":
                queue = self_eval.logged_questions(CONFIG_RUNS)
            for round_nr in range(ROUNDS + 1):  # round 0 = no lessons yet
                selected = []
                if round_nr > 0:
                    if strategy == "committee":
                        selected, new = committee.next_lessons(groups, K)
                    elif strategy == "farmanizer":
                        selected, new = farmanizer.next_lessons(train, K, rng)
                    elif strategy == "self_eval":
                        selected, new = self_eval.next_lessons(queue, K)
                    else:
                        selected = SELECTORS[strategy](pool, K, rng)
                        pool = [q for q in pool if q not in selected]
                        new = [f"Q: {train[q]['question']}\nA: {train[q]['human_answer']}" for q in selected]
                    lessons += new
                LESSONS_DIR.mkdir(exist_ok=True)
                lessons_file = LESSONS_DIR / f"{strategy}_rep{repeat}_r{round_nr}.json"
                lessons_file.write_text(json.dumps(lessons, indent=2, ensure_ascii=False))
                with ThreadPoolExecutor(WORKERS) as ex:
                    answers = list(ex.map(lambda item: score(item, lessons), test))
                agree = sum(a["agreement"] == "agree" for a in answers) / len(answers)
                print(strategy, repeat, round_nr, f"score {agree:.2f}")
                save_result({
                    "strategy": strategy,
                    "repeat": repeat,
                    "round": round_nr,
                    "answers_used": len(lessons),
                    "score": agree,
                    "questions": selected,
                    "answers": answers,
                })


if __name__ == "__main__":
    main()