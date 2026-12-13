"""Farmanizer: generate new questions that resemble the train bank, about other parts of the source data."""
from openpyxl.utils import get_column_letter

from active_learning.cells import read_range, workbook
from active_learning.constants import FARMANIZER_MAX_TRIES, FARMANIZER_ROWS, SOURCE_DATA
from active_learning.oracle import EXPERIMENT, ask_oracle, known_values, model
from active_learning.prompts import GENERATE


def random_cells(rng, rows=FARMANIZER_ROWS):
    """A random window of a random experiment workbook: (location, cell text)."""
    path = rng.choice(sorted((SOURCE_DATA / "experiments").glob("*.xlsx")))
    wb = workbook(path)
    sheet = rng.choice(wb.sheetnames)
    ws = wb[sheet]
    start = rng.randint(1, max(1, (ws.max_row or 1) - rows))
    cells = f"A{start}:{get_column_letter(min(ws.max_column or 1, 30))}{start + rows - 1}"
    return f"experiments/{path.name}:{sheet}!{cells}", read_range(path, sheet, cells)


def next_lessons(train, k, rng, max_tries=FARMANIZER_MAX_TRIES):
    """Generate questions until k are answered; an abstained question costs no budget (at most max_tries)."""
    asked, lessons = [], []
    while len(lessons) < k and len(asked) < max_tries:
        examples = "\n\n".join(q["question"] for q in rng.sample(list(train.values()), 3))
        location, cells = random_cells(rng)
        prompt = f"Example questions:\n{examples}\n\nSource cells ({location}):\n{cells}"
        question = model.invoke([{"role": "system", "content": GENERATE},
                                 {"role": "user", "content": prompt}]).text
        known = known_values({EXPERIMENT.search(location).group()})  # a free-text question: the whole experiment
        answer = ask_oracle(question, known, extra=f"Source cells:\n{cells}\n\n")
        asked.append({"location": location, "question": question, "answer": answer})
        if answer:
            lessons.append(f"Q: {question}\nA: {answer}")
    return asked, lessons