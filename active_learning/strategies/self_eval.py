"""Self-evaluation: questions the harness agent logged itself while unsure, least confident first."""
import json
from pathlib import Path

from active_learning.oracle import EXPERIMENT, ask_oracle, known_values


def logged_questions(run_dirs):
    """All questions logged in these runs, least confident first (no confidence given = 50)."""
    found = []
    for run in run_dirs:
        path = Path(run, "questions.json")
        if path.exists():
            found += [{**q, "run": Path(run).name} for q in json.loads(path.read_text())]
    return sorted(found, key=lambda q: q.get("confidence", 50))


def next_lessons(queue, k):
    """Take logged questions until k are answered; an abstained question costs no budget."""
    asked, lessons = [], []
    while queue and len(lessons) < k:
        q = queue.pop(0)
        known = known_values(set(EXPERIMENT.findall(q["question"] + " " + q["context"])))
        extra = f"Context:\n{q['context']}\n\nThe harmonizer assumed:\n{q['assumed_answer']}\n\n"
        answer = ask_oracle(q["question"], known, extra)
        asked.append({"run": q["run"], "id": q["id"], "confidence": q.get("confidence"),
                      "question": q["question"], "answer": answer})
        if answer:
            lessons.append(f"Q: {q['question']}\nA: {answer}")
    return asked, lessons