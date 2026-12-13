"""Settings of the active-learning experiment: paths, model, experiment and strategies.

The model itself (MODEL_NAME, REASONING) comes from src/constants.py, so it is always the same as the harness.
"""
from pathlib import Path

# Paths
REPO = Path(__file__).resolve().parents[1]
AL_DIR = REPO / "active_learning"
TRAIN_FILE = AL_DIR / "data/train.json"
TEST_FILE = AL_DIR / "data/test.json"
PROCESSING_PLAYBOOK_INDEX = AL_DIR / "data/chroma"  # search index of the clean processing playbook
RESULTS_DIR = AL_DIR / "results"
RESULTS_FILE = RESULTS_DIR / "results.jsonl"
LESSONS_DIR = AL_DIR / "playbooks"
SOURCE_DATA = REPO / "input/noise_data"
ICASA_CSV = REPO / "data/target/harmonization_template/scheme/icasa_variable.csv"
GT_DIR = Path.home() / "ground_truth/global_potato"  # harness can not see it

# Model calls (a lost connection fails after TIMEOUT_S and is retried)
TIMEOUT_S = 120
MAX_RETRIES = 3

# Experiment
STRATEGIES = ["random"]  # "random", "committee", "farmanizer", "self_eval"
CONFIG_RUNS = []  # harness runs of the configs (Global Potato), used by committee and self_eval
BUDGET = 50  # expert answers per strategy
ROUNDS = 5
K = BUDGET // ROUNDS  # questions per round
REPEATS = 1
TEST_LIMIT = None  # None = all 178 test questions
WORKERS = 8  # test questions answered at the same time

# Strategies and helpers
MAX_CELLS = 300  # most source cells shown for one location
FARMANIZER_ROWS = 12  # rows in one random source window
FARMANIZER_MAX_TRIES = 60  # stop generating after this many questions in one round