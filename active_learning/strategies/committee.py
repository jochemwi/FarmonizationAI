"""Committee: find where harness runs with different configurations disagree, and ask about it."""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

from active_learning.oracle import REPO, ask_oracle, collect, known_values, model
from active_learning.prompts import QUESTION

ICASA = {r["Variable_Name"]: r for r in csv.DictReader(
    open(REPO / "data/target/harmonization_template/scheme/icasa_variable.csv", encoding="utf-8-sig"))}


def disagreements(run_dirs):
    """Every (experiment, table, column) where the runs do not give the same values."""
    runs = {Path(r).name: collect(r) for r in run_dirs}
    keys = set().union(*(values for values, _ in runs.values()))
    found = []
    for key in sorted(keys):
        per_run = {name: sorted(values.get(key, set())) for name, (values, _) in runs.items()}
        if len({tuple(v) for v in per_run.values()}) > 1:
            experiment, table, column = key
            where = set().union(*(sources.get((experiment, table), set()) for _, sources in runs.values()))
            if not where and (REPO / f"input/noise_data/experiments/{experiment}.xlsx").exists():
                where = {f"experiments/{experiment}.xlsx"}  # no run cited a row: fall back to the workbook
            found.append({"experiment": experiment, "table": table, "column": column,
                          "values": per_run, "sources": sorted(where)[:5]})
    return found


def group(found):
    """One group per (table, column, kind): the same disagreement across experiments is one question.

    kind is "values" (all runs filled it, differently) or "missing" (some runs left it empty).
    Order: value conflicts first, then the groups that cover the most experiments.
    """
    groups = defaultdict(list)
    for d in found:
        kind = "missing" if any(not v for v in d["values"].values()) else "values"
        groups[(d["table"], d["column"], kind)].append(d)
    return sorted(groups.items(), key=lambda g: (g[0][2] != "values", -len(g[1])))


def make_question(table, column, kind, items):
    """One LLM call: turn a group of disagreements into one question for the expert."""
    var = ICASA.get(column, {})
    examples = "\n".join(f"{d['experiment']} (source: {', '.join(d['sources']) or 'unknown'}): {json.dumps(d['values'])}"
                         for d in items[:2])
    prompt = (f"Target: {table}.{column} ({kind} disagreement in {len(items)} experiments)\n"
              f"ICASA definition: {var.get('Description', 'unknown')} | unit: {var.get('Unit_or_type', 'unknown')}\n\n"
              f"Values per run:\n{examples}")
    return model.invoke([{"role": "system", "content": QUESTION},
                         {"role": "user", "content": prompt}]).text


def next_lessons(groups, k):
    """Take groups until k are answered; an abstained question costs no budget."""
    asked, lessons = [], []
    while groups and len(lessons) < k:
        (table, column, kind), items = groups.pop(0)
        question = make_question(table, column, kind, items)
        known = known_values({d["experiment"] for d in items}, table, column)
        answer = ask_oracle(question, known)
        asked.append({"target": f"{table}.{column}", "kind": kind, "question": question, "answer": answer})
        if answer:
            lessons.append(f"Q: {question}\nA: {answer}")
    return asked, lessons


if __name__ == "__main__":
    groups = group(disagreements(sys.argv[1:]))
    print(len(groups), "groups")
    for (table, column, kind), items in groups[:15]:
        print(f"{len(items):3} experiments  {kind:8} {table}.{column}")
    for (table, column, kind), items in groups[:3]:
        print("\n" + make_question(table, column, kind, items))