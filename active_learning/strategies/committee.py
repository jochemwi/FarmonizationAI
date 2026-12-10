"""Committee: find where harness runs with different configurations disagree, and ask about it."""
import csv
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model

from src.constants import MODEL_NAME, REASONING

REPO = Path(__file__).resolve().parents[2]
load_dotenv(REPO / ".env")
model = init_chat_model(MODEL_NAME, reasoning=REASONING, use_responses_api=True, temperature=0)
ICASA = {r["Variable_Name"]: r for r in csv.DictReader(
    open(REPO / "data/target/harmonization_template/scheme/icasa_variable.csv", encoding="utf-8-sig"))}

EXPERIMENT = re.compile(r"[A-Z]{4}\d{4}|SYN\d\d")  # e.g. ANMG9901, CPLI0201
SOURCE = re.compile(r"(?:experiments|soils|weather)/[^\s:;,()\"]+(?::[^!\s\"]+!(?:row \d+|[A-Z]+\d+(?::[A-Z]+\d+)?))?")
SKIP = {"source_comments", "ai_comments"}

QUESTION = """You write one question for a domain expert in harmonizing agricultural field-trial data to the ICASA standard.
Several harmonization runs processed the same source data but disagree on one target column.
Ask the expert the one decision that would resolve this disagreement (for example a unit, a mapping or whether the value belongs here).
Name the source locations, the experiments and the conflicting values. Do not answer the question yourself. Reply with the question only."""

GT_DIR = Path.home() / "ground_truth/global_potato"

ORACLE = """You are a domain expert in harmonizing agricultural field-trial data to the ICASA standard.
Answer the question below using the verified target values. They are correct but incomplete:
a value or experiment that is not listed is unknown, not wrong.
If the verified values settle the question for some experiments only, answer for those and say the rest is unknown.
Give your answer as a decision with a general rule (for example a unit, a conversion or a mapping) that also applies to other experiments.
Do not list the verified values themselves.
If the verified values settle nothing, reply only: UNKNOWN"""

def clean(value):
    """Make values comparable: round numbers, keep dates and text as they are."""
    try:
        return str(round(float(value), 2))
    except ValueError:
        return value.strip()


def collect(run_dir):
    """For one run: {(experiment, table, column): values} and {(experiment, table): source locations}."""
    values, sources = defaultdict(set), defaultdict(set)
    folder = Path(run_dir, "submission") if Path(run_dir, "submission").is_dir() else Path(run_dir)
    for path in folder.glob("*.csv"):
        if path.stem == "Dictionary":
            continue
        with path.open(newline="", encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                ids = " ".join(str(v) for k, v in row.items() if k and k.endswith(("_id", "_ids")))
                match = EXPERIMENT.search(ids)
                if not match:
                    continue
                experiment = match.group()
                sources[(experiment, path.stem)].update(SOURCE.findall(row.get("source_comments") or ""))
                for column, value in row.items():
                    if column and value and not value.startswith("obs:") and column not in SKIP and not column.endswith(("_id", "_ids")):
                        values[(experiment, path.stem, column)].add(clean(value))
    return values, sources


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
                where = {f"experiments/{experiment}.xlsx"}
            found.append({"experiment": experiment, "table": table, "column": column,
                          "values": per_run, "sources": sorted(where)[:5]})
    return found


def group(found):
    """One group per (table, column, kind): the same disagreement across experiments is one question."""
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

def oracle(question, table, column, items):
    """Simulated expert: answer from the ground truth, or None when the ground truth does not cover it."""
    gt, _ = collect(GT_DIR)
    known = {d["experiment"]: sorted(gt[(d["experiment"], table, column)])
             for d in items if (d["experiment"], table, column) in gt}
    if not known:
        return None
    prompt = f"Question:\n{question}\n\nVerified target values for {table}.{column}:\n{json.dumps(known)}"
    answer = model.invoke([{"role": "system", "content": ORACLE},
                           {"role": "user", "content": prompt}]).text
    return None if answer.strip() == "UNKNOWN" else answer

def next_lessons(groups, k):
    """Take the next k groups: ask a question about each, let the oracle answer. Abstained questions still cost budget."""
    asked, lessons = [], []
    for (table, column, kind), items in groups[:k]:
        question = make_question(table, column, kind, items)
        answer = oracle(question, table, column, items)
        asked.append({"target": f"{table}.{column}", "kind": kind, "question": question, "answer": answer})
        if answer:
            lessons.append(f"Q: {question}\nA: {answer}")
    del groups[:k]
    return asked, lessons


if __name__ == "__main__":
    groups = group(disagreements(sys.argv[1:]))
    print(len(groups), "groups")
    for (table, column, kind), items in groups[:15]:
        print(f"{len(items):3} experiments  {kind:8} {table}.{column}")
    for (table, column, kind), items in groups[:3]:
        print("\n" + make_question(table, column, kind, items))