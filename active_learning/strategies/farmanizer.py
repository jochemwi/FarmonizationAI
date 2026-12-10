"""Farmanizer: generate new questions that resemble the train bank, about other parts of the source data."""
import json

from openpyxl.utils import get_column_letter

from active_learning.cells import DATA, read_range, workbook
from active_learning.strategies.committee import EXPERIMENT, GT_DIR, ORACLE, collect, model
from active_learning.prompts import GENERATE, ORACLE


def random_cells(rng, rows=12):
    """A random window of a random experiment workbook: (location, cell text)."""
    path = rng.choice(sorted((DATA / "experiments").glob("*.xlsx")))
    wb = workbook(path)
    sheet = rng.choice(wb.sheetnames)
    ws = wb[sheet]
    start = rng.randint(1, max(1, (ws.max_row or 1) - rows))
    cells = f"A{start}:{get_column_letter(min(ws.max_column or 1, 30))}{start + rows - 1}"
    return f"experiments/{path.name}:{sheet}!{cells}", read_range(path, sheet, cells)


def oracle(question, experiment, cells):
    """Simulated expert for a free-text question: the source cells plus all ground-truth values of that experiment."""
    gt, _ = collect(GT_DIR)
    known = {f"{t}.{c}": sorted(v) for (e, t, c), v in gt.items() if e == experiment}
    if not known:
        return None
    prompt = (f"Question:\n{question}\n\nSource cells:\n{cells}\n\n"
              f"Verified target values for {experiment}:\n{json.dumps(known)}")
    answer = model.invoke([{"role": "system", "content": ORACLE},
                           {"role": "user", "content": prompt}]).text
    return None if answer.strip() == "UNKNOWN" else answer


def next_lessons(train, k, rng, max_tries=60):
    """Generate questions until k are answered; an abstained question costs no budget (at most max_tries)."""
    asked, lessons = [], []
    while len(lessons) < k and len(asked) < max_tries:
        examples = "\n\n".join(q["question"] for q in rng.sample(list(train.values()), 3))
        location, cells = random_cells(rng)
        prompt = f"Example questions:\n{examples}\n\nSource cells ({location}):\n{cells}"
        question = model.invoke([{"role": "system", "content": GENERATE},
                                 {"role": "user", "content": prompt}]).text
        answer = oracle(question, EXPERIMENT.search(location).group(), cells)
        asked.append({"location": location, "question": question, "answer": answer})
        if answer:
            lessons.append(f"Q: {question}\nA: {answer}")
    return asked, lessons