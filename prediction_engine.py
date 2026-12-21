"""Prediction centre: 10-number columns from a chosen number range, recorded before the draw.

Every column is chosen by a fixed, documented method that sees only draws dated strictly
before the target draw. Official columns are written to an append-only, hash-chained ledger
(data/predictions.json) before the draw and are scored against the result afterwards. The
same methods are also replayed over past draws (retrospective simulation) so their record can
be judged at once. In a fair draw no method can raise the expected matches of a 10-number
column above 10*22/80 = 2.75; the record below shows how each method has actually done.
The JavaScript generator in web/app.js mirrors these methods exactly (same tie rules and the
same FNV-1a + mulberry32 random stream) so columns made in the browser match the ledger.
"""
import datetime as dt, hashlib, json, math, pathlib

N, K, PICK = 80, 22, 10
VERSION = 'tahmin-v2'   # v2 adds five methods; the five v1 methods are unchanged
DEFAULT_POOL = (5, 41)
LEDGER = pathlib.Path(__file__).resolve().parent / 'data' / 'predictions.json'
TZ = dt.timezone(dt.timedelta(hours=3))   # Europe/Istanbul, no DST since 2016
CUTOFF_HOUR = 18                          # columns for day D must exist before D 18:00 Istanbul
PRIZE_TIERS = (10, 9, 8, 7, 6, 0)
DECAY = 0.9659363289248456              # 0.5 ** (1/20): half-life of 20 draws, fixed literal for JS parity
PRIOR = 5.5                             # 20 pseudo-draws at 22/80
ZERO = '0' * 64
METHOD_ORDER = ('sicak', 'egilim', 'gecikme', 'dengeli', 'rastgele', 'soguk', 'uzun', 'tekrar', 'karma', 'uyarlamali')
METHOD_NAMES = {
    'sicak': 'Sıcak sayılar (son 100 çekiliş frekansı)',
    'egilim': 'Eğilim (yakın çekilişlere ağırlık)',
    'gecikme': 'Gecikme (en uzun süredir çıkmayanlar)',
    'dengeli': 'Dengeli karma (her bantta 2 sayı)',
    'rastgele': 'Rastgele kontrol kolonu',
    'soguk': 'Soğuk sayılar (son 100 çekilişte en az çıkanlar)',
    'uzun': 'Uzun dönem (tüm arşivde en sık çıkanlar)',
    'tekrar': 'Tekrar (son çekilişte çıkanlar önce)',
    'karma': 'Sıcak + gecikme karışımı',
    'uyarlamali': 'Kendini güncelleyen (son 30 çekilişte en iyi yöntem)',
}
METHOD_PLAIN = {
    'sicak': 'Son 100 çekilişte en sık çıkan 10 sayı.',
    'egilim': 'Yakın çekilişlere daha çok ağırlık vererek en sık çıkan 10 sayı.',
    'gecikme': 'En uzun süredir hiç çıkmayan 10 sayı.',
    'dengeli': 'Aralığı 5 eşit parçaya bölüp her parçadan en sık çıkan 2 sayı.',
    'rastgele': 'Tamamen rastgele 10 sayı. Diğer yöntemler bundan iyi değilse şansın ötesinde bir şey yok demektir.',
    'soguk': 'Son 100 çekilişte en az çıkan 10 sayı.',
    'uzun': '2002\'den bu yana tüm arşivde en sık çıkan 10 sayı.',
    'tekrar': 'Son çekilişte çıkan sayılar önce, eksik kalanlar en sık çıkanlardan.',
    'karma': 'Sıcak sayılarla gecikmiş sayılar sırayla, 5 + 5.',
    'uyarlamali': 'Diğer 9 yöntemi son 30 çekilişte sınar, en çok tutturanın kolonunu kullanır. Her çekilişten sonra seçimini kendisi yeniler.',
}
V1_METHODS = ('sicak', 'egilim', 'gecikme', 'dengeli', 'rastgele')
ADAPT_WINDOW = 30
CANDIDATES = tuple(m for m in METHOD_ORDER if m != 'uyarlamali')

def method_version(m):
    return 'tahmin-v1' if m in V1_METHODS else 'tahmin-v2'

def hgeom(n, k, draw, hit):
    if hit < 0 or hit > k or draw - hit > n - k:
        return 0.0
    return math.comb(k, hit) * math.comb(n - k, draw - hit) / math.comb(n, draw)

THEORY = [hgeom(N, K, PICK, k) for k in range(PICK + 1)]
EXPECTED_HITS = PICK * K / N
HITS_SD = math.sqrt(PICK * (K / N) * (1 - K / N) * (N - PICK) / (N - 1))
PRIZE_P = sum(THEORY[k] for k in PRIZE_TIERS)

def check_pool(lo, hi):
    lo, hi = int(lo), int(hi)
    if not (1 <= lo < hi <= N) or hi - lo + 1 < PICK:
        raise ValueError('Number range must lie in 1–80 and hold at least 10 numbers')
    return lo, hi

def clean(rows):
    out = [r for r in rows if isinstance(r.get('numbers'), list) and len(r['numbers']) == K
           and len(set(r['numbers'])) == K and all(type(x) is int and 1 <= x <= N for x in r['numbers'])]
    return sorted(out, key=lambda r: r['day'])

def fnv1a(text):
    h = 0x811c9dc5
    for b in text.encode('utf-8'):
        h ^= b
        h = (h * 0x01000193) & 0xffffffff
    return h

def mulberry32(seed):
    a = seed & 0xffffffff
    while True:
        a = (a + 0x6D2B79F5) & 0xffffffff
        t = a
        t = ((t ^ (t >> 15)) * (t | 1)) & 0xffffffff
        t ^= (t + (((t ^ (t >> 7)) * (t | 61)) & 0xffffffff)) & 0xffffffff
        yield ((t ^ (t >> 14)) & 0xffffffff) / 4294967296

def _top(scores, pool, k=PICK):
    return sorted(sorted(pool, key=lambda x: (-scores[x], x))[:k])

def _counts(train):
    c = [0] * (N + 1)
    for r in train:
        for x in r['numbers']:
            c[x] += 1
    return c

def m_sicak(train, pool, target):
    recent = train[-100:]
    c = _counts(recent); n = len(recent)
    s = {x: (c[x] + PRIOR) / (n + 20) for x in pool}
    return _top(s, pool)

def m_egilim(train, pool, target):
    w = [0.0] * (N + 1); total = 0.0; f = 1.0
    for r in reversed(train[-300:]):
        total += f
        for x in r['numbers']:
            w[x] += f
        f *= DECAY
    s = {x: (w[x] + PRIOR) / (total + 20) for x in pool}
    return _top(s, pool)

def m_gecikme(train, pool, target):
    last = {}
    for i, r in enumerate(train):
        for x in r['numbers']:
            last[x] = i
    n = len(train)
    s = {x: n - last.get(x, -1) for x in pool}
    return _top(s, pool)

def m_dengeli(train, pool, target):
    c = _counts(train); n = len(train)
    s = {x: (c[x] + PRIOR) / (n + 20) for x in pool}
    pool = sorted(pool); size = len(pool); out = []
    for b in range(5):
        band = pool[b * size // 5:(b + 1) * size // 5]
        out += _top(s, band, 2)
    return sorted(out)

def m_rastgele(train, pool, target):
    pool = sorted(pool); rnd = mulberry32(fnv1a(f'{target}|rastgele|{pool[0]}-{pool[-1]}'))
    arr = list(pool)
    for i in range(len(arr) - 1, 0, -1):
        j = int(next(rnd) * (i + 1)); arr[i], arr[j] = arr[j], arr[i]
    return sorted(arr[:PICK])

def _rank(scores, pool):
    return sorted(pool, key=lambda x: (-scores[x], x))

def m_soguk(train, pool, target):
    recent = train[-100:]
    c = _counts(recent); n = len(recent)
    s = {x: -((c[x] + PRIOR) / (n + 20)) for x in pool}
    return _top(s, pool)

def m_uzun(train, pool, target):
    c = _counts(train); n = len(train)
    s = {x: (c[x] + PRIOR) / (n + 20) for x in pool}
    return _top(s, pool)

def m_tekrar(train, pool, target):
    recent = train[-100:]
    c = _counts(recent); n = len(recent)
    last = set(train[-1]['numbers']) if train else set()
    s = {x: (1.0 if x in last else 0.0) + (c[x] + PRIOR) / (n + 20) for x in pool}
    return _top(s, pool)

def m_karma(train, pool, target):
    recent = train[-100:]
    c = _counts(recent); n = len(recent)
    hot = _rank({x: (c[x] + PRIOR) / (n + 20) for x in pool}, pool)
    seen = {}
    for i, r in enumerate(train):
        for x in r['numbers']:
            seen[x] = i
    late = _rank({x: len(train) - seen.get(x, -1) for x in pool}, pool)
    out = []; a = b = 0
    while len(out) < PICK:
        src = hot if len(out) % 2 == 0 else late
        while True:
            if src is hot:
                x = hot[a]; a += 1
            else:
                x = late[b]; b += 1
            if x not in out:
                out.append(x); break
    return sorted(out)

def adaptive_choice(train, pool, window=ADAPT_WINDOW, precomputed=None):
    """Score every candidate on the last `window` draws of `train`, each seeing only earlier draws.
    Returns (chosen method, total hits per method). Ties go to the earlier method in METHOD_ORDER."""
    n = len(train); totals = {m: 0 for m in CANDIDATES}
    for j in range(max(0, n - window), n):
        for m in CANDIDATES:
            if precomputed is not None:
                totals[m] += precomputed[m][j]
            else:
                totals[m] += hits(METHODS[m](train[:j], pool, train[j]['day']), train[j]['numbers'])
    best = max(CANDIDATES, key=lambda m: (totals[m], -CANDIDATES.index(m)))
    return best, totals

def m_uyarlamali(train, pool, target, precomputed=None):
    best, _ = adaptive_choice(train, pool, precomputed=precomputed)
    return METHODS[best](train, pool, target)

METHODS = {'sicak': m_sicak, 'egilim': m_egilim, 'gecikme': m_gecikme, 'dengeli': m_dengeli, 'rastgele': m_rastgele,
           'soguk': m_soguk, 'uzun': m_uzun, 'tekrar': m_tekrar, 'karma': m_karma, 'uyarlamali': m_uyarlamali}

def predict(rows, target, lo=DEFAULT_POOL[0], hi=DEFAULT_POOL[1], methods=METHOD_ORDER):
    """Columns for `target` using only draws dated strictly before it."""
    lo, hi = check_pool(lo, hi)
    train = [r for r in clean(rows) if r['day'] < target]
    pool = list(range(lo, hi + 1))
    return {m: METHODS[m](train, pool, target) for m in methods}, train

def hits(column, numbers):
    return len(set(column) & set(numbers))

def tier(h):
    return h in PRIZE_TIERS

def _z_p(mean, n):
    if n < 1:
        return None, None
    z = (mean - EXPECTED_HITS) / (HITS_SD / math.sqrt(n))
    return z, math.erfc(abs(z) / math.sqrt(2))

def _holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i]); out = [None] * len(ps); running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(ps) - rank) * ps[i])); out[i] = running
    return out

def summarise(hit_lists):
    rows = []
    for m in METHOD_ORDER:
        hs = hit_lists.get(m, [])
        n = len(hs); mean = sum(hs) / n if n else None
        z, p = _z_p(mean, n) if n else (None, None)
        dist = [hs.count(k) for k in range(PICK + 1)]
        rows.append(dict(method=m, name=METHOD_NAMES[m], n=n, mean_hits=mean, expected=EXPECTED_HITS,
                         z=z, p=p, distribution=dist, prize_hits=sum(dist[k] for k in PRIZE_TIERS),
                         prize_expected=n * PRIZE_P, best=max(hs) if hs else None))
    ps = [r['p'] for r in rows if r['p'] is not None]
    adj = iter(_holm(ps)) if ps else iter(())
    for r in rows:
        r['holm_p'] = next(adj) if r['p'] is not None else None
        r['beats_expected'] = bool(r['holm_p'] is not None and r['holm_p'] < 0.05 and r['mean_hits'] > EXPECTED_HITS)
    return rows

_RETRO = {}

def retrospective(rows, last=200, lo=DEFAULT_POOL[0], hi=DEFAULT_POOL[1], min_train=100):
    """Replay every method over the most recent `last` draws, each seeing only earlier draws."""
    lo, hi = check_pool(lo, hi)
    rows = clean(rows)
    key = (hashlib.sha256(_canon([[r['day'], r['numbers']] for r in rows]).encode()).hexdigest(), last, lo, hi, min_train)
    if key in _RETRO:
        return _RETRO[key]
    _RETRO.clear(); _RETRO[key] = result = _retro(rows, last, lo, hi, min_train)
    return result

def _retro(rows, last, lo, hi, min_train):
    pool = list(range(lo, hi + 1)); hit_lists = {m: [] for m in METHOD_ORDER}; recent = []
    start = max(min_train, len(rows) - last)
    # Candidate columns for every draw the adaptive method may look back on, computed once.
    first = max(0, start - ADAPT_WINDOW)
    cols = {m: {} for m in CANDIDATES}; pre = {m: {} for m in CANDIDATES}
    for j in range(first, len(rows)):
        for m in CANDIDATES:
            c = METHODS[m](rows[:j], pool, rows[j]['day']); cols[m][j] = c; pre[m][j] = hits(c, rows[j]['numbers'])
    for i in range(start, len(rows)):
        train, target = rows[:i], rows[i]
        rec = dict(day=target['day'], columns={})
        for m in METHOD_ORDER:
            if m == 'uyarlamali':
                best, _ = adaptive_choice(train, pool, precomputed=pre); col = cols[best][i]
            else:
                col = cols[m][i]
            h = hits(col, target['numbers'])
            hit_lists[m].append(h); rec['columns'][m] = dict(numbers=col, hits=h)
        recent.append(rec)
    return dict(version=VERSION, pool=[lo, hi], targets=len(recent), first=recent[0]['day'] if recent else None,
                last=recent[-1]['day'] if recent else None, summary=summarise(hit_lists), recent=recent[-20:][::-1],
                note='Geriye dönük simülasyon: her hedef çekilişte yöntem yalnızca önceki çekilişleri gördü. '
                     'Gerçek zamanlı kayıt değildir; canlı kayıtlar ayrıca tutulur.')

# ---------- ledger ----------
def _canon(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(',', ':'))

def record_id(rec):
    body = {k: v for k, v in rec.items() if k != 'id'}
    return hashlib.sha256(_canon(body).encode('utf-8')).hexdigest()

def load_ledger(path=LEDGER):
    path = pathlib.Path(path)
    if not path.exists():
        return {'version': VERSION, 'records': []}
    data = json.loads(path.read_text(encoding='utf-8'))
    verify_chain(data)
    return data

def verify_chain(ledger):
    prev = ZERO
    for rec in ledger.get('records', []):
        if rec.get('prev') != prev or rec.get('id') != record_id(rec):
            raise ValueError(f"Prediction ledger tampered or broken at {rec.get('target_day')} {rec.get('method')}")
        if len(rec['numbers']) != PICK or len(set(rec['numbers'])) != PICK:
            raise ValueError('Ledger column must hold 10 distinct numbers')
        if rec['train_last_day'] is not None and rec['train_last_day'] >= rec['target_day']:
            raise ValueError('Ledger column trained on its own target draw')
        if rec['created_at'] >= f"{rec['target_day']}T{CUTOFF_HOUR:02d}:00:00+03:00":
            raise ValueError('Ledger column created after the cutoff')
        prev = rec['id']
    return True

def check_append_only(old, new):
    """Every record of the earlier ledger must stay, byte for byte and in order, at the start of the new one."""
    verify_chain(new)
    before, after = old.get('records', []), new.get('records', [])
    if len(after) < len(before):
        raise ValueError(f'Prediction ledger lost records ({len(before)} -> {len(after)})')
    for i, rec in enumerate(before):
        if _canon(after[i]) != _canon(rec):
            raise ValueError(f"Prediction ledger record changed: {rec.get('target_day')} {rec.get('method')}")
    return len(after) - len(before)

def next_target(rows, now):
    """First Monday/Friday with no result whose 18:00 Istanbul cutoff is still ahead."""
    have = {r['day'] for r in clean(rows)}; last = max(have) if have else '0000-00-00'
    local = now.astimezone(TZ); d = local.date()
    for _ in range(15):
        iso = d.isoformat()
        cutoff = dt.datetime(d.year, d.month, d.day, CUTOFF_HOUR, tzinfo=TZ)
        if d.weekday() in (0, 4) and iso not in have and iso > last and local < cutoff:
            return iso
        d += dt.timedelta(days=1)
    return None

def append_for_next(ledger, rows, now, data_sha256):
    """Add a column for every method that has none yet for the next draw (before its cutoff).
    Methods introduced later are therefore recorded for the very next draw too. Never edits old records."""
    verify_chain(ledger)
    target = next_target(rows, now)
    if target is None:
        return []
    have = {r['method'] for r in ledger['records'] if r['target_day'] == target}
    missing = [m for m in METHOD_ORDER if m not in have]
    if not missing:
        return []
    cols, train = predict(rows, target, methods=missing)
    chosen, _ = adaptive_choice(train, list(range(DEFAULT_POOL[0], DEFAULT_POOL[1] + 1)))
    created = now.astimezone(TZ).replace(microsecond=0).isoformat()
    prev = ledger['records'][-1]['id'] if ledger['records'] else ZERO; added = []
    for m in missing:
        rec = dict(prev=prev, created_at=created, target_day=target, method=m, method_version=method_version(m),
                   pool=list(DEFAULT_POOL), numbers=cols[m], train_n=len(train),
                   train_last_day=train[-1]['day'] if train else None, data_sha256=data_sha256)
        if m == 'uyarlamali':
            rec['chosen'] = chosen
        rec['id'] = record_id(rec); ledger['records'].append(rec); added.append(rec); prev = rec['id']
    verify_chain(ledger)
    return added

def evaluate_ledger(ledger, rows):
    by_day = {r['day']: r for r in clean(rows)}; last = max(by_day) if by_day else None
    out = []; hit_lists = {m: [] for m in METHOD_ORDER}
    for rec in ledger.get('records', []):
        draw = by_day.get(rec['target_day'])
        e = dict(rec)
        if draw:
            h = hits(rec['numbers'], draw['numbers']); e.update(status='SCORED', hits=h, prize_tier=tier(h),
                                                              matched=sorted(set(rec['numbers']) & set(draw['numbers'])))
            hit_lists[rec['method']].append(h)
        elif last and rec['target_day'] < last:
            e.update(status='NO_RESULT', hits=None)
        else:
            e.update(status='PENDING', hits=None)
        out.append(e)
    return out, summarise(hit_lists)

def state(rows, ledger=None, now=None):
    ledger = load_ledger() if ledger is None else ledger
    now = now or dt.datetime.now(dt.timezone.utc)
    records, live = evaluate_ledger(ledger, rows)
    target = next_target(rows, now)
    recorded_days = {r['target_day'] for r in ledger.get('records', [])}
    first = min(recorded_days) if recorded_days else None
    missed = [r['day'] for r in clean(rows) if first and r['day'] >= first and r['day'] not in recorded_days]
    preview = None
    pending = [r for r in records if r['status'] == 'PENDING']
    if target and not any(r['target_day'] == target for r in records):
        cols, train = predict(rows, target)
        preview = dict(target_day=target, columns=cols, train_n=len(train),
                       note='Önizleme: henüz kayda geçmedi; bir sonraki otomatik çalışmada kayda alınır.')
    adaptive = None
    # Explain the adaptive choice only for the columns users actually see: recorded ones if they include
    # the adaptive method (tahmin-v2 records), otherwise the preview of the next draw.
    focus = None
    if pending and any(r['method'] == 'uyarlamali' and r['target_day'] == pending[0]['target_day'] for r in pending):
        focus = pending[0]['target_day']
    elif not pending and preview:
        focus = preview['target_day']
    if focus:
        tr = [r for r in clean(rows) if r['day'] < focus]
        chosen, totals = adaptive_choice(tr, list(range(DEFAULT_POOL[0], DEFAULT_POOL[1] + 1)))
        adaptive = dict(target_day=focus, chosen=chosen, totals=totals, window=ADAPT_WINDOW,
                        draws=min(ADAPT_WINDOW, len(tr)))
    return dict(version=VERSION, pool=list(DEFAULT_POOL), methods=METHOD_NAMES, order=list(METHOD_ORDER),
                plain=METHOD_PLAIN, method_versions={m: method_version(m) for m in METHOD_ORDER}, adaptive=adaptive,
                theory=THEORY, expected_hits=EXPECTED_HITS, prize_probability=PRIZE_P,
                cutoff=f'{CUTOFF_HOUR:02d}:00 (İstanbul)', next_target=target, preview=preview,
                pending=pending, records=records[::-1][:300], record_count=len(records), live_summary=live,
                missed=missed, chain_verified=True, ledger_start=first,
                chain_head=ledger['records'][-1]['id'] if ledger.get('records') else ZERO,
                retrospective=retrospective(rows),
                disclaimer='Kolonlar istatistiksel yöntemlerle seçilir. Adil bir çekilişte hiçbir yöntem 10 sayılık '
                           'kolonun beklenen isabetini (2,75) artıramaz; kazanma garantisi yoktur. Her yöntemin '
                           'gerçek başarısı aşağıda kayıt altındadır.')
