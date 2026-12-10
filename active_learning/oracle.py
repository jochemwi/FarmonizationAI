"""The simulated expert, shared by committee, farmanizer and self_eval.

It reads harness output tables (and the ground truth, which has the same format)
and answers a generated question from the ground-truth values, or abstains.
"""
import csv
import json
import re
from collections import defaultdict
from pathlib import Path

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model

from active_learning.prompts import ORACLE
from src.constants import MODEL_NAME, REASONING

REPO = Path(__file__).resolve().parents[1]
load_dotenv(REPO / ".env")

# Same model and settings as the harness. A lost connection fails after 2 minutes and is retried.
model = init_chat_model(MODEL_NAME, reasoning=REASONING, use_responses_api=True, temperature=0,
                        timeout=120, max_retries=3)

GT_DIR = Path.home() / "ground_truth/global_potato"  # outside the repo, so the harness can never see it
EXPERIMENT = re.compile(r"[A-Z]{4}\d{4}|SYN\d\d")  # experiment code inside an ID, e.g. ANMG9901, CPLI0201
SOURCE = re.compile(r"(?:experiments|soils|weather)/[^\s:;,()\"]+(?::[^!\s\"]+!(?:row \d+|[A-Z]+\d+(?::[A-Z]+\d+)?))?")
SKIP = {"source_comments", "ai_comments"}  # free text, not data


def clean(value):
    """Make values comparable: round numbers, keep dates and text as they are."""
    try:
        return str(round(float(value), 2))
    except ValueError:
        return value.strip()


def is_data(column, value):
    """True for a filled data cell; False for ID columns, comments and links between tables ("obs:...")."""
    if not column or not value or column in SKIP:
        return False
    if column.endswith(("_id", "_ids")) or value.startswith("obs:"):
        return False
    return True


def collect(folder):
    """Read one run (or the ground truth).

    Returns {(experiment, table, column): set of values}
    and {(experiment, table): source locations cited in source_comments}.
    """
    values, sources = defaultdict(set), defaultdict(set)
    if Path(folder, "submission").is_dir():  # a harness run keeps its tables in submission/
        folder = Path(folder, "submission")
    for path in Path(folder).glob("*.csv"):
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
                    if is_data(column, value):
                        values[(experiment, path.stem, column)].add(clean(value))
    return values, sources


GT, _ = collect(GT_DIR)  # read once; empty when the ground truth is not on this machine


def known_values(experiments, table=None, column=None):
    """Ground-truth values for these experiments, optionally for one table.column only."""
    return {f"{e} {t}.{c}": sorted(v) for (e, t, c), v in GT.items()
            if e in experiments and table in (None, t) and column in (None, c)}


def ask_oracle(question, known, extra=""):
    """Answer the question from the known ground-truth values, or return None (abstain)."""
    if not known:
        return None
    prompt = f"Question:\n{question}\n\n{extra}Verified target values:\n{json.dumps(known)}"
    answer = model.invoke([{"role": "system", "content": ORACLE},
                           {"role": "user", "content": prompt}]).text
    return None if answer.strip() == "UNKNOWN" else answer