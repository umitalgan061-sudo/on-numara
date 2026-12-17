"""Fixed 5–41 user pool, full 1–80 research universe. No predictive advantage."""
import math, random, collections, itertools, statistics, datetime
GLOBAL_RESEARCH_POOL=tuple(range(1,81))
USER_COUPON_POOL=tuple(range(5,42))
POOL=set(USER_COUPON_POOL)
VERSION='5-41-v1'
def valid_set(s):
    return isinstance(s,(list,tuple)) and len(s)==10 and all(type(n) is int and n in POOL for n in s) and len(set(s))==10 and list(s)==sorted(s)
def valid_batch(sets):
    return isinstance(sets,list) and len(sets)==10 and all(valid_set(s) for s in sets) and len({tuple(s) for s in sets})==10
def sample_batch(seed):
    rng=random.Random(seed); result=[]; seen=set()
    while len(result)<10:
        s=tuple(sorted(rng.sample(USER_COUPON_POOL,10)))
        if s not in seen: seen.add(s);result.append(list(s))
    assert valid_batch(result)
    return result
def hgeom(N,K,n,k):
    if not max(0,n-(N-K))<=k<=min(K,n):return 0.
    return math.comb(K,k)*math.comb(N-K,n-k)/math.comb(N,n)
def pool_probability(k):return hgeom(80,37,22,k)
def conditional_probability(pool_hits,k):return hgeom(37,pool_hits,10,k)
def history(rows):
    result=[]
    for r in sorted(rows,key=lambda r:r['day']):
        nums=sorted(POOL.intersection(r['numbers'])); k=len(nums)
        result.append(dict(day=r['day'],number=r['number'],status=r['status'],numbers=nums,count=k,outside=22-k,odd=sum(n%2 for n in nums),even=sum(n%2==0 for n in nums),adjacent=sum(b-a==1 for a,b in zip(nums,nums[1:])),conditional_10=conditional_probability(k,10)))
    return result
def summary(rows):
    h=history(rows); n=len(h); counts=collections.Counter(x['count'] for x in h)
    return dict(version=VERSION,minimum=5,maximum=41,size=37,draw_size=22,columns=10,per_column=10,observations=n,mean=statistics.mean(x['count'] for x in h) if n else None,observed_at_least_10=sum(x['count']>=10 for x in h)/n if n else None,expected=22*37/80,theory_at_least_10=sum(pool_probability(k) for k in range(10,23)),fixed_column_all_10=hgeom(80,22,10,10),combinations={str(k):math.comb(37,k) for k in (2,3,4,5,10)},distribution=[dict(k=k,count=counts[k],observed=counts[k]/n if n else None,theory=pool_probability(k)) for k in range(23)],history=h)
def profiles(rows):
    rows=sorted(rows,key=lambda r:r['day']); n=len(rows); out=[]
    for x in USER_COUPON_POOL:
        seen=[i for i,r in enumerate(rows) if x in r['numbers']]
        gaps=[b-a for a,b in zip(seen,seen[1:])]
        out.append(dict(number=x,count=len(seen),rate=len(seen)/n if n else None,last=rows[seen[-1]]['day'] if seen else None,mean_gap=statistics.mean(gaps) if gaps else None,longest_observed_gap=max([b-a-1 for a,b in zip([-1]+seen,seen+[n])],default=0) if n else None))
    return out
def windows(rows):
    rows=sorted(rows,key=lambda r:r['day'])
    result=[]
    for size in (5,10,15,20,30,50,75,100,150,200,250,500):
        s=summary(rows[-size:]);result.append(dict(window=str(size),n=s['observations'],complete=len(rows)>=size,mean=s['mean'],at_least_10=s['observed_at_least_10']))
    for years in (1,2,5,10):
        end=datetime.date.fromisoformat(rows[-1]['day']) if rows else datetime.date.today()
        try: start=end.replace(year=end.year-years)
        except ValueError:start=end.replace(year=end.year-years,day=28)
        s=summary([r for r in rows if datetime.date.fromisoformat(r['day'])>=start]);result.append(dict(window=f'{years} yıl',n=s['observations'],complete=False,mean=s['mean'],at_least_10=s['observed_at_least_10']))
    s=summary(rows);result.append(dict(window='Tümü',n=len(rows),complete=False,mean=s['mean'],at_least_10=s['observed_at_least_10']));return result
def alternative_pools(rows):
    return [dict(start=a,end=a+36,n=len(rows),mean=statistics.mean(sum(a<=n<=a+36 for n in r['numbers']) for r in rows) if rows else None) for a in range(1,45)]
def combination_counts(rows,k):
    if k not in (2,3,4,5):raise ValueError('k')
    return collections.Counter(c for r in rows for c in itertools.combinations(sorted(POOL.intersection(r['numbers'])),k))
def diversity(sets):
    if not valid_batch(sets):raise ValueError('invalid pool batch')
    counts=collections.Counter(x for s in sets for x in s)
    overlaps=[len(set(a)&set(b)) for a,b in itertools.combinations(sets,2)]
    return dict(coverage=len(counts),mean_overlap=statistics.mean(overlaps),mean_jaccard=statistics.mean(x/(20-x) for x in overlaps),counts={str(n):counts[n] for n in USER_COUPON_POOL})
def simulate_pool(trials=10000,seed=42):
    if type(trials) is not int or not 1<=trials<=10000000:raise ValueError('1–10.000.000')
    rng=random.Random(seed); cumulative=[]; total=0
    for k in range(23):total+=pool_probability(k);cumulative.append(total)
    # Exact marginal distribution sampling; not individual physical draws.
    import bisect
    counts=[0]*23
    for _ in range(trials):counts[min(22,bisect.bisect_left(cumulative,rng.random()))]+=1
    return [dict(k=k,count=v,observed=v/trials,theory=pool_probability(k)) for k,v in enumerate(counts)]
def research_state(rows):
    return dict(summary=summary(rows),profiles=profiles(rows),windows=windows(rows),alternatives=alternative_pools(rows),pairs=[dict(numbers=list(k),count=v) for k,v in combination_counts(rows,2).most_common(20)],triples=[dict(numbers=list(k),count=v) for k,v in combination_counts(rows,3).most_common(20)])
