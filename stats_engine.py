"""Descriptive statistics for 1–80 On Numara draws. No prediction, no advantage claims.

Every function takes draw rows (day, numbers with 22 unique values in 1..80) and returns
plain JSON-ready structures with the sample size and the theoretical reference next to
each observed value. Dependence from drawing without replacement is accounted for where
a test statistic is reported.
"""
import collections, itertools, math, statistics

N, K = 80, 22                       # numbers in the drum, numbers drawn
P = K / N                           # inclusion probability of one number
WINDOWS = (5, 10, 20, 30, 50, 75, 100, 150, 200, 250, 500)
METHOD_VERSION = 'stats-v1'


# ---------- small numeric helpers (no SciPy dependency) ----------
def comb(n, k):
    return math.comb(n, k) if 0 <= k <= n else 0

def hypergeom_pmf(total, success, draws, k):
    return comb(success, k) * comb(total - success, draws - k) / comb(total, draws) if 0 <= k <= draws else 0.0

def normal_sf(z):
    return 0.5 * math.erfc(z / math.sqrt(2))

def chi2_sf(x, df):
    """Upper tail of the chi-square distribution (regularized gamma Q)."""
    if x <= 0:
        return 1.0
    return _gammaincc(df / 2.0, x / 2.0)

def _gammaincc(a, x):
    if x < a + 1:
        term = total = 1.0 / a
        n = a
        for _ in range(1000):
            n += 1
            term *= x / n
            total += term
            if abs(term) < abs(total) * 1e-15:
                break
        return max(0.0, 1.0 - total * math.exp(-x + a * math.log(x) - math.lgamma(a)))
    b = x + 1 - a; c = 1 / 1e-300; d = 1 / b; h = d
    for i in range(1, 1000):
        an = -i * (i - a); b += 2
        d = an * d + b; d = 1e-300 if abs(d) < 1e-300 else d
        c = b + an / c; c = 1e-300 if abs(c) < 1e-300 else c
        d = 1 / d; delta = d * c; h *= delta
        if abs(delta - 1) < 1e-15:
            break
    return min(1.0, math.exp(-x + a * math.log(x) - math.lgamma(a)) * h)

def _betacf(a, b, x):
    qab, qap, qam = a + b, a + 1, a - 1
    c, d = 1.0, 1 - qab * x / qap
    d = 1e-300 if abs(d) < 1e-300 else d
    d = 1 / d; h = d
    for m in range(1, 300):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1 + aa * d; d = 1e-300 if abs(d) < 1e-300 else d
        c = 1 + aa / c; c = 1e-300 if abs(c) < 1e-300 else c
        d = 1 / d; h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1 + aa * d; d = 1e-300 if abs(d) < 1e-300 else d
        c = 1 + aa / c; c = 1e-300 if abs(c) < 1e-300 else c
        d = 1 / d; delta = d * c; h *= delta
        if abs(delta - 1) < 1e-14:
            break
    return h

def beta_cdf(x, a, b):
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    front = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x))
    if x < (a + 1) / (a + b + 2):
        return front * _betacf(a, b, x) / a
    return 1 - front * _betacf(b, a, 1 - x) / b

def beta_ppf(q, a, b):
    lo, hi = 0.0, 1.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if beta_cdf(mid, a, b) < q:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2

def wilson(k, n, z=1.96):
    if not n:
        return None
    p = k / n; den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [max(0.0, c - h), min(1.0, c + h)]

def holm(pvalues):
    """Holm–Bonferroni adjusted p-values, same order as the input."""
    order = sorted(range(len(pvalues)), key=lambda i: pvalues[i])
    m = len(pvalues); adjusted = [0.0] * m; running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * pvalues[i]))
        adjusted[i] = running
    return adjusted


# ---------- theoretical references ----------
def theory_odd():
    return [hypergeom_pmf(N, 40, K, k) for k in range(K + 1)]

theory_low = theory_odd  # 40 numbers in 1–40, 40 in 41–80: same distribution

def expected_consecutive():
    """Expected count of consecutive pairs (n, n+1) both drawn in one draw."""
    return 79 * (K * (K - 1)) / (N * (N - 1))

def sum_reference():
    mean = K * (N + 1) / 2
    var = K * (N * N - 1) / 12 * (N - K) / (N - 1)
    return mean, math.sqrt(var)


# ---------- analyses ----------
def clean_rows(rows):
    out = []
    for r in rows:
        nums = r.get('numbers') or []
        if len(nums) == K and len(set(nums)) == K and all(type(x) is int and 1 <= x <= N for x in nums):
            out.append(r)
    return sorted(out, key=lambda r: r['day'])

def structure(rows):
    rows = clean_rows(rows); n = len(rows)
    odd = collections.Counter(sum(x % 2 for x in r['numbers']) for r in rows)
    low = collections.Counter(sum(x <= 40 for x in r['numbers']) for r in rows)
    consec = [sum(1 for a, b in zip(sorted(r['numbers']), sorted(r['numbers'])[1:]) if b - a == 1) for r in rows]
    sums = [sum(r['numbers']) for r in rows]
    t_odd = theory_odd(); smean, ssd = sum_reference()
    return {
        'n': n,
        'odd': [dict(k=k, count=odd[k], observed=odd[k] / n if n else None, theory=t_odd[k]) for k in range(4, 19)],
        'low': [dict(k=k, count=low[k], observed=low[k] / n if n else None, theory=t_odd[k]) for k in range(4, 19)],
        'odd_mean': statistics.mean(odd.elements()) if n else None, 'odd_expected': K / 2,
        'low_mean': statistics.mean(low.elements()) if n else None, 'low_expected': K / 2,
        'consecutive_mean': statistics.mean(consec) if n else None, 'consecutive_expected': expected_consecutive(),
        'sum_mean': statistics.mean(sums) if n else None, 'sum_sd': statistics.pstdev(sums) if n > 1 else None,
        'sum_expected': smean, 'sum_expected_sd': ssd,
        'sum_lag1': _lag1(sums),
    }

def _lag1(xs):
    if len(xs) < 3:
        return None
    try:
        return statistics.correlation(xs[:-1], xs[1:])
    except statistics.StatisticsError:
        return None

def counts(rows):
    c = collections.Counter(x for r in rows for x in r['numbers'])
    return [c[i] for i in range(1, N + 1)]

def chi_square(rows):
    """Uniformity test for the 80 counts, scaled for sampling without replacement.

    Var(C_i) = n p (1-p) and Cov(C_i, C_j) = -n p (1-p) / 79, so
    T = sum (C_i - np)^2 / (n p (1-p) * 80/79) is approximately chi-square with 79 df.
    """
    rows = clean_rows(rows); n = len(rows)
    if n < 5:
        return dict(n=n, status='INSUFFICIENT_SAMPLE', statistic=None, df=79, p_value=None)
    c = counts(rows); e = n * P
    t = sum((x - e) ** 2 for x in c) / (n * P * (1 - P) * N / (N - 1))
    return dict(n=n, status='OK', statistic=t, df=79, p_value=chi2_sf(t, 79), expected_count=e,
                note='Without-replacement dependence corrected; descriptive check of uniformity, not a prediction.')

def entropy(rows):
    rows = clean_rows(rows); c = counts(rows); total = sum(c)
    if not total:
        return dict(n=0, bits=None, max_bits=math.log2(N), ratio=None)
    h = -sum((x / total) * math.log2(x / total) for x in c if x)
    return dict(n=len(rows), bits=h, max_bits=math.log2(N), ratio=h / math.log2(N))

def bayes(rows, strength=20.0):
    """Beta-binomial posterior for each number's inclusion rate, prior centred on 22/80."""
    rows = clean_rows(rows); n = len(rows); c = counts(rows)
    a0, b0 = strength * P, strength * (1 - P)
    out = []
    for i, k in enumerate(c, 1):
        a, b = a0 + k, b0 + n - k
        out.append(dict(number=i, count=k, posterior_mean=a / (a + b),
                        credible_95=[beta_ppf(0.025, a, b), beta_ppf(0.975, a, b)],
                        prob_above_reference=1 - beta_cdf(P, a, b)))
    return dict(n=n, prior=dict(alpha=a0, beta=b0, mean=P, strength=strength), numbers=out)

def anomalies(rows, alpha=0.05):
    """Per-number two-sided z tests with Holm correction across all 80 numbers."""
    rows = clean_rows(rows); n = len(rows); c = counts(rows)
    if n < 20:
        return dict(n=n, status='INSUFFICIENT_SAMPLE', flagged=[], tested=80)
    sd = math.sqrt(n * P * (1 - P)); z = [(k - n * P) / sd for k in c]
    p = [2 * normal_sf(abs(v)) for v in z]; adj = holm(p)
    flagged = [dict(number=i + 1, count=c[i], z=z[i], p=p[i], p_holm=adj[i]) for i in range(N) if adj[i] < alpha]
    return dict(n=n, status='OK', tested=80, alpha=alpha, flagged=flagged,
                smallest_p_holm=min(adj), note='Holm–Bonferroni across 80 tests; a flag is a descriptive deviation, not a forecast.')

def co_occurrence(rows, top=20):
    rows = clean_rows(rows); n = len(rows)
    pairs = collections.Counter(); triples = collections.Counter()
    for r in rows:
        s = sorted(r['numbers'])
        pairs.update(itertools.combinations(s, 2)); triples.update(itertools.combinations(s, 3))
    e2 = n * (K * (K - 1)) / (N * (N - 1)); e3 = n * (K * (K - 1) * (K - 2)) / (N * (N - 1) * (N - 2))
    return dict(n=n, pair_expected=e2, triple_expected=e3,
                pairs=[dict(numbers=list(k), count=v) for k, v in pairs.most_common(top)],
                triples=[dict(numbers=list(k), count=v) for k, v in triples.most_common(top)],
                note='The most frequent of 3,160 pairs or 82,160 triples is expected to exceed its mean by chance.')

def windows(rows):
    rows = clean_rows(rows); out = []
    for size in WINDOWS + ('all',):
        part = rows if size == 'all' else rows[-size:]
        out.append(dict(window=str(size), n=len(part), complete=size == 'all' or len(rows) >= size, counts=counts(part),
                        first=part[0]['day'] if part else None, last=part[-1]['day'] if part else None))
    return out

def yearly(rows):
    rows = clean_rows(rows); groups = collections.defaultdict(list)
    for r in rows:
        groups[r['day'][:4]].append(r)
    out = []
    for y, rs in sorted(groups.items()):
        out.append(dict(year=int(y), n=len(rs), odd_mean=statistics.mean(sum(x % 2 for x in r['numbers']) for r in rs),
                        sum_mean=statistics.mean(sum(r['numbers']) for r in rs), entropy_ratio=entropy(rs)['ratio']))
    return out

def report(rows, scope):
    rows = clean_rows(rows)
    return dict(version=METHOD_VERSION, scope=scope, n=len(rows), first=rows[0]['day'] if rows else None,
                last=rows[-1]['day'] if rows else None, structure=structure(rows), chi_square=chi_square(rows),
                entropy=entropy(rows), bayes=bayes(rows), anomalies=anomalies(rows), co_occurrence=co_occurrence(rows),
                windows=windows(rows), yearly=yearly(rows),
                limitations='Descriptive only. Archive incomplete; most records single-source. Past frequencies do not predict fair draws.')
