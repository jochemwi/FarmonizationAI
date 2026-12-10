"""Random baseline: pick questions from the train pool at random."""
import random


def select(pool: list[str], k: int, rng: random.Random) -> list[str]:
    """Pick k different question IDs from the pool."""
    return rng.sample(pool, k)