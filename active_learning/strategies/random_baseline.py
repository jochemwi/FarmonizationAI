import random

def select(pool: list[str], k: int, rng: random.Random) -> list[str]:
    """pick k  different question ids from the pool"""
    return rng.sample(pool,k)