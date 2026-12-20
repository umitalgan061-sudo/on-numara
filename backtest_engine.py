"""Walk-forward backtesting with strict chronological separation.

At every target draw a method sees only draws dated strictly before the target. Methods
produce an inclusion probability for each of the 80 numbers; they are scored with the
Brier score and log loss over all 80 numbers, and by the matches of their ten highest
probability numbers. The uniform reference (22/80 for every number, 2.75 expected matches)
is exact. Differences are tested against the reference and corrected with Holm across
all method and window combinations. Results are descriptive evidence about the archive;
none of them is a forecast.
"""
import hashlib, json, math, statistics
from stats_engine import N, K, P, holm, normal_sf, clean_rows

VERSION = 'walk-forward-v1'
EXPECTED_HITS = 10 * P
HITS_SD = math.sqrt(10 * P * (1 - P) * (N - 10) / (N - 1))
CONFIGS = (
    dict(window='expanding', size=None, min_train=30),
    dict(window='rolling', size=30, min_train=30),
    dict(window='rolling', size=100, min_train=100),
)

def _smoothed(train, strength=20.0):
    c = [0] * N
    for r in train:
        for x in r['numbers']:
            c[x - 1] += 1
    n = len(train)
    return [(k + strength * P) / (n + strength) for k in c]

def _recency(train, half_life=20.0, strength=20.0):
    w = [0.0] * N; total = 0.0; decay = 0.5 ** (1 / half_life)
    for age, r in enumerate(reversed(train)):
        f = decay ** age; total += f
        for x in r['numbers']:
            w[x - 1] += f
    return [(v + strength * P) / (total + strength) for v in w]

METHODS = {
    'uniform': lambda train: [P] * N,
    'frequency': _smoothed,
    'recency': _recency,
}

def top10(probs):
    return [i + 1 for i in sorted(range(N), key=lambda i: (-probs[i], i))[:10]]

def _score(probs, target):
    t = set(target)
    brier = sum((p - (i + 1 in t)) ** 2 for i, p in enumerate(probs)) / N
    eps = 1e-12
    loss = -sum(math.log(max(eps, p)) if i + 1 in t else math.log(max(eps, 1 - p)) for i, p in enumerate(probs)) / N
    return brier, loss

def walk_forward(rows, config, methods=None, extra_methods=None, trace=False):
    rows = clean_rows(rows)
    methods = dict(METHODS if methods is None else methods)
    methods.update(extra_methods or {})
    results = {m: dict(brier=[], loss=[], hits=[]) for m in methods}
    targets = 0; traced = []
    for i in range(config['min_train'], len(rows)):
        target = rows[i]
        train = rows[:i] if config['window'] == 'expanding' else rows[max(0, i - config['size']):i]
        if not train or max(r['day'] for r in train) >= target['day']:
            raise AssertionError('Chronological leakage')
        targets += 1
        for name, fn in methods.items():
            probs = fn(train)
            b, l = _score(probs, target['numbers'])
            results[name]['brier'].append(b); results[name]['loss'].append(l)
            results[name]['hits'].append(EXPECTED_HITS if name == 'uniform' else len(set(top10(probs)) & set(target['numbers'])))
            if trace:
                traced.append((target['day'], name, b))
    out = []
    base = results.get('uniform')
    for name, r in results.items():
        m = len(r['hits'])
        row = dict(method=name, targets=m, mean_brier=statistics.mean(r['brier']) if m else None,
                   mean_log_loss=statistics.mean(r['loss']) if m else None,
                   mean_hits=statistics.mean(r['hits']) if m else None, expected_hits=EXPECTED_HITS,
                   z_hits=None, p_hits=None, brier_diff=None, p_brier=None)
        if m and name != 'uniform':
            row['z_hits'] = (row['mean_hits'] - EXPECTED_HITS) / (HITS_SD / math.sqrt(m))
            row['p_hits'] = 2 * normal_sf(abs(row['z_hits']))
            diffs = [a - b for a, b in zip(r['brier'], base['brier'])]
            row['brier_diff'] = statistics.mean(diffs)
            sd = statistics.pstdev(diffs) if m > 1 else 0
            row['p_brier'] = 2 * normal_sf(abs(row['brier_diff']) / (sd / math.sqrt(m))) if sd > 0 else 1.0
        out.append(row)
    result = dict(config=config, targets=targets, methods=out)
    if trace:
        result['trace'] = traced
    return result

def run(rows, scope, data_sha256, extra_methods=None):
    runs = [walk_forward(rows, cfg, extra_methods=extra_methods) for cfg in CONFIGS]
    tests = [(ri, mi, key) for ri, r in enumerate(runs) for mi, m in enumerate(r['methods'])
             for key in ('p_hits', 'p_brier') if m[key] is not None]
    adjusted = holm([runs[ri]['methods'][mi][key] for ri, mi, key in tests]) if tests else []
    for (ri, mi, key), a in zip(tests, adjusted):
        runs[ri]['methods'][mi][key + '_holm'] = a
    beats = [dict(window=r['config']['window'], size=r['config']['size'], method=m['method'])
             for r in runs for m in r['methods']
             if m['method'] != 'uniform' and m.get('p_brier_holm', 1) < 0.05 and (m['brier_diff'] or 0) < 0]
    body = dict(version=VERSION, scope=scope, data_sha256=data_sha256, n=len(clean_rows(rows)), runs=runs,
                tests=len(tests), beats_uniform=beats,
                conclusion='No method beat the uniform reference after correction.' if not beats else
                'Some methods scored better than uniform after correction; treat as a lead for independent replication, not as a forecast.',
                limitations='Archive incomplete and mostly single-source. Holm correction over all reported tests. Normal approximations.')
    body['id'] = hashlib.sha256(json.dumps([data_sha256, VERSION, scope, [c for c in CONFIGS]], sort_keys=True).encode()).hexdigest()
    return body
