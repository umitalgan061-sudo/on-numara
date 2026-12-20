"""Exact combination mathematics for 10-number columns and 11–15 number systems.

On Numara: 22 of 80 numbers are drawn; a column holds 10 numbers; prize categories are
10, 9, 8, 7, 6 and 0 matches. A system of n numbers (n > 10) plays every 10-number
subset, C(n, 10) columns. Columns of one system share numbers, so their outcomes are
strongly dependent; everything here is computed exactly from the joint distribution of
how many system numbers are drawn, never by multiplying single-column chances.
No prize amounts or costs are assumed: those depend on the operator's current rules.
"""
import itertools, math, random

N, K, COLUMN = 80, 22, 10
PRIZE_CATEGORIES = (10, 9, 8, 7, 6, 0)
SYSTEM_SIZES = tuple(range(10, 16))
VERSION = 'combination-v1'

def comb(n, k):
    return math.comb(n, k) if 0 <= k <= n else 0

def column_probability(k):
    """Probability that one fixed 10-number column has exactly k matches."""
    return comb(K, k) * comb(N - K, COLUMN - k) / comb(N, COLUMN)

def system_hit_probability(n, h):
    """Probability that exactly h of the n system numbers are drawn."""
    return comb(K, h) * comb(N - K, n - h) / comb(N, n)

def columns_with_matches(n, h, k):
    """Number of the C(n,10) columns with exactly k matches when h system numbers are drawn."""
    return comb(h, k) * comb(n - h, COLUMN - k)

def system_table(n):
    if n not in SYSTEM_SIZES:
        raise ValueError('System size must be 10–15')
    columns = comb(n, COLUMN)
    rows = []
    for k in PRIZE_CATEGORIES:
        expected = sum(system_hit_probability(n, h) * columns_with_matches(n, h, k) for h in range(0, n + 1))
        at_least_one = sum(system_hit_probability(n, h) for h in range(0, n + 1) if columns_with_matches(n, h, k) > 0)
        rows.append(dict(category=k, expected_columns=expected, prob_at_least_one=at_least_one,
                         single_column=column_probability(k)))
    any_prize = sum(system_hit_probability(n, h) for h in range(0, n + 1)
                    if any(columns_with_matches(n, h, k) > 0 for k in PRIZE_CATEGORIES))
    breakdown = [dict(hits=h, probability=system_hit_probability(n, h),
                      columns={str(k): columns_with_matches(n, h, k) for k in PRIZE_CATEGORIES})
                 for h in range(0, n + 1) if system_hit_probability(n, h) > 1e-15]
    return dict(n=n, columns=columns, categories=rows, prob_any_category=any_prize, breakdown=breakdown)

def all_systems():
    return dict(version=VERSION, prize_categories=list(PRIZE_CATEGORIES),
                single_column=[dict(k=k, probability=column_probability(k)) for k in range(COLUMN + 1)],
                systems=[system_table(n) for n in SYSTEM_SIZES],
                note='Exact hypergeometric results. Columns of a system are dependent. No cost, prize amount or expected value assumed.')

def expand_system(numbers):
    nums = sorted(set(numbers))
    if not 10 <= len(nums) <= 15 or len(nums) != len(numbers) or any(type(x) is not int or not 1 <= x <= N for x in nums):
        raise ValueError('10–15 different numbers in 1–80 required')
    return [list(c) for c in itertools.combinations(nums, COLUMN)]

def overlap(columns):
    """Pairwise overlap and number coverage of a set of columns."""
    cols = [set(c) for c in columns]
    pairs = [len(a & b) for a, b in itertools.combinations(cols, 2)]
    cover = set().union(*cols) if cols else set()
    return dict(columns=len(cols), coverage=len(cover), mean_overlap=sum(pairs) / len(pairs) if pairs else None,
                max_overlap=max(pairs) if pairs else None)

def random_reference(count, seed, pool=range(1, N + 1)):
    rng = random.Random(seed); seen = set(); out = []
    pool = tuple(pool)
    if count > comb(len(pool), COLUMN):
        raise ValueError('Too many columns for pool')
    while len(out) < count:
        c = tuple(sorted(rng.sample(pool, COLUMN)))
        if c not in seen:
            seen.add(c); out.append(list(c))
    return out
