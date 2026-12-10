"""Self-evaluation: questions the harness agent logged itself while unsure, least confident first."""
import json
from pathlib import Path

from active_learning.prompts import ORACLE
from active_learning.strategies.committee import EXPERIMENT, GT_DIR, collect, model


def logged_questions(run_dirs):
    """All questions logged in these runs, least confident first (no confidence given = 50)."""
    found = []
    for run in run_dirs:
        path = Path(run, "questions.json")
        if path.exists():
            found += [{**q, "run": Path(run).name} for q in json.loads(path.read_text())]
    return sorted(found, key=lambda q: q.get("confidence", 50))


def oracle(q):
    """Simulated expert: the logged question, its context and assumption, plus the ground truth of the experiments it names."""
    gt, _ = collect(GT_DIR)
    experiments = set(EXPERIMENT.findall(q["question"] + " " + q["context"]))
    known = {f"{e} {t}.{c}": sorted(v) for (e, t, c), v in gt.items() if e in experiments}
    if not known:
        return None
    prompt = (f"Question:\n{q['question']}\n\nContext:\n{q['context']}\n\n"
              f"The harmonizer assumed:\n{q['assumed_answer']}\n\nVerified target values:\n{json.dumps(known)}")
    answer = model.invoke([{"role": "system", "content": ORACLE},
                           {"role": "user", "content": prompt}]).text
    return None if answer.strip() == "UNKNOWN" else answer


def next_lessons(queue, k):
    """Take logged questions until k are answered; an abstained question costs no budget."""
    asked, lessons = [], []
    while queue and len(lessons) < k:
        q = queue.pop(0)
        answer = oracle(q)
        asked.append({"run": q["run"], "id": q["id"], "confidence": q.get("confidence"),
                      "question": q["question"], "answer": answer})
        if answer:
            lessons.append(f"Q: {q['question']}\nA: {answer}")
    return asked, lessons