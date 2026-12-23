"""Descriptive replay of published outcomes only. Python 3.10+, standard library."""
import csv, statistics as s, json, itertools, hashlib, math
from pathlib import Path
F = Path(__file__).resolve().parent
manifest = json.loads((F / 'index.json').read_text())

# Fetch only pinned data and verify the original Git blob identifiers.
D = {}
for row in manifest['data']:
    i = row['id']
    path = F / 'raw' / str(i)
    if path.exists():
        raw = path.read_bytes()
    else:
        from urllib.request import urlopen
        url = 'https://raw.githubusercontent.com/SWE-bench/experiments/' + manifest['pin'] + '/' + row['dir'] + '/per_instance_details.json'
        with urlopen(url, timeout=60) as r:
            raw = r.read()
    if hashlib.sha1(('blob %d\x00' % len(raw)).encode() + raw).hexdigest() != row['sha']:
        raise ValueError('blob mismatch')
    d = {k: [int(v['resolved']), v['cost']] for k, v in json.loads(raw).items()}
    if i == 29:

        # Excluded because published per-case outcomes disagree with the run summary.
        assert sum((a for a, c in d.values())) == 0 and row['score'] == 69.6
        continue
    assert len(d) == 500 and abs(sum((a for a, c in d.values())) / 5 - row['score']) < 1e-06
    assert all((a in [0, 1] and math.isfinite(c) and (c >= 0) for a, c in d.values()))
    assert abs(sum((c for a, c in d.values())) - row['cost']) < 1e-05
    D[i] = d
ids = sorted(D[19])
assert all((sorted(d) == ids for d in D.values()))
feb = list(range(20, 28))

def tie(x):
    return hashlib.sha256(('aperture1/' + x).encode()).digest()

def dump(name, rows):
    with open(F / (name + '.csv'), 'w', newline='') as h:
        w = csv.DictWriter(h, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

# Compare equal numbers of cases with the target held out.
rows = []
for group, pairs in [('dated', [(19, j, [8, 14, 16]) for j in feb]), ('cross', [(i, j, [k for k in feb if k not in (i, j)]) for i, j in itertools.permutations(feb, 2)])]:
    for b, j, h in pairs:
        base = {k for k in ids if D[b][k][0]}
        losses = {k for k in base if not D[j][k][0]}
        wins = {k for k in ids if k not in base and D[j][k][0]}
        N = {k: sum((1 - D[m][k][0] for m in h)) for k in ids}
        blind = {k for k in losses if N[k] == 0}
        totals = {m: sum((x[1] for x in D[m].values())) for m in h + [j, b]}
        share = {k: s.mean((D[m][k][1] / totals[m] for m in h + [b])) for k in ids}
        orders = {
            'history': sorted(base, key=lambda k: (-N[k], tie(k))),
            'prior_cost': sorted(base, key=lambda k: (-D[b][k][1], tie(k))),
            'risk_per_cost': sorted(base, key=lambda k: (-(N[k] + 1) / share[k], tie(k))),
            'fixed': sorted(base, key=tie),
            'midrange': sorted(base, key=lambda k: (abs(N[k] - len(h) / 2), tie(k)))}
        for n in (50, 100, 200):
            for name in ['uniform_all', 'uniform_pass', *orders, 'reserve']:
                if name.startswith('uniform'):
                    pool = base if name == 'uniform_pass' else set(ids)
                    w = {k: n / len(pool) for k in pool}
                elif name == 'reserve':
                    core = set(orders['history'][:4 * n // 5])
                    w = {k: 1 if k in core else (n - len(core)) / (len(base) - len(core)) for k in base}
                else:
                    w = {k: 1 for k in orders[name][:n]}

                def count(S):
                    return sum((w.get(k, 0) for k in sorted(S)))
                assert abs(count(ids) - n) < 1e-07
                cost = sum((w.get(k, 0) * D[j][k][1] for k in ids))
                rows.append(dict(
                    group=group,
                    baseline=b,
                    target=j,
                    n=n,
                    policy=name,
                    losses=len(losses),
                    hits=count(losses),
                    recall=count(losses) / len(losses),
                    wins=len(wins),
                    gains_selected=count(wins),
                    novel=len(blind),
                    novel_hits=count(blind),
                    cost=cost,
                    full=totals[j],
                    fraction=cost / totals[j],
                    zero_cost_hits=count([k for k in losses if not D[j][k][1]])))
dump('comparisons', rows)

# Summaries report pooled event recall and the average per comparison.
out = []
for (group, n, p), g in itertools.groupby(sorted(rows, key=lambda x: (x['group'], x['n'], x['policy'])), key=lambda x: (x['group'], x['n'], x['policy'])):
    a = list(g)

    def sm(k):
        return sum((x[k] for x in a))
    out.append(dict(
        group=group,
        n=n,
        policy=p,
        comparisons=len(a),
        losses=sm('losses'),
        hits=sm('hits'),
        micro=sm('hits') / sm('losses'),
        macro=sm('recall') / len(a),
        low=min((x['recall'] for x in a)),
        high=max((x['recall'] for x in a)),
        cost_share=sm('cost') / sm('full'),
        avg_cost_share=sm('fraction') / len(a),
        novel=sm('novel'),
        novel_hits=sm('novel_hits'),
        cost=sm('cost'),
        total=sm('full')))
dump('summary', out)
print(*out[0].keys())
for x in out:
    if x['n'] == 100 or x['policy'] == 'history':
        print(' '.join((str(round(v, 4)) if type(v) == float else str(v) for v in x.values())))

# Exploratory checks on the dated replay only. Compare the first 100 slots.
H = [8, 14, 16]
base = sorted((k for k in ids if D[19][k][0]))
miss = {k: sum((1 - D[m][k][0] for m in H)) for k in base}
loss = {j: {k for k in base if not D[j][k][0]} for j in feb}
blind = {j: {k for k in loss[j] if miss[k] == 0} for j in feb}

def evaluate(order, j):
    keep = set(order[:100])
    return [len(loss[j] & keep), len(blind[j] & keep), sum((D[j][k][1] for k in order[:100])), next((i + 1 for i, k in enumerate(order) if k in loss[j]))]
print('prior failure counts', {n: list(miss.values()).count(n) for n in range(4)})
print('unique losses', len(set.union(*loss.values())), len(set.union(*blind.values())))
print('cost zeros', [(j, k, k in loss[j]) for j in feb for k in ids if D[j][k][1] == 0])
print('net wins', sum((len({k for k in ids if not D[19][k][0] and D[j][k][0]}) for j in feb)))
sens = []
for z in range(250):

    def h(k):
        return hashlib.sha256((f'aperture{z}/' + k).encode()).digest()
    hist = sorted(base, key=lambda k: (-miss[k], h(k)))
    safe = sorted([k for k in base if not miss[k]], key=lambda k: (-D[19][k][1], h(k)))
    for name, order in [('history', hist), ('shuffle', sorted(base, key=h)), ('cost', sorted(base, key=lambda k: (-D[19][k][1], h(k))))] + [('swap' + str(n), hist[:100 - n] + safe[:n] + [k for k in hist[100 - n:] if k not in safe[:n]]) for n in [10, 20, 30]]:
        assert len(order) == len(set(order)) == len(base)
        a = [evaluate(order, j) for j in feb]
        sens.append(dict(
            seed=z,
            policy=name,
            hits=sum((x[0] for x in a)),
            novel_hits=sum((x[1] for x in a)),
            cost=sum((x[2] for x in a)),
            mean_first_position=s.mean((x[3] for x in a))))
dump('sensitivity', sens)
print('Sensitivity ranges (min, mean, max) for hits, previously stable hits, cost and first position')
for p in sorted({x['policy'] for x in sens}):
    t = [x for x in sens if x['policy'] == p]
    print(p, [(round(min(y), 3), round(s.mean(y), 3), round(max(y), 3)) for y in [[x[k] for x in t] for k in ('hits', 'novel_hits', 'cost', 'mean_first_position')]])

# Count distinct IDs and outcomes for a matched change.
print('Target, losses, baseline history hits at 100')
for j in feb:
    print(j, len(loss[j]), len(loss[j] & set(sorted(base, key=lambda k: (-miss[k], tie(k)))[:100])))

# Matched anticipated spend. Weight tasks by average normalized cost of

# the baseline and three earlier runs. No target prices or outcomes in ranking.
hist = sorted(base, key=lambda k: (-miss[k], tie(k)))
weights = {k: s.mean((D[m][k][1] / sum((c for y, c in D[m].values())) for m in H + [19])) for k in base}

def clip(order, amount):
    keep = []
    for k in order:
        if amount - weights[k] < 0:
            break
        keep.append(k)
        amount -= weights[k]
    return keep
matched = []
safe = sorted((k for k in base if not miss[k]), key=lambda k: (-D[19][k][1], tie(k)))
for amount in [0.1, 0.2, 0.4]:
    for p, order in [('history', hist), ('prior_cost', sorted(base, key=lambda k: (-D[19][k][1], tie(k)))), ('risk_per_cost', sorted(base, key=lambda k: (-(1 + miss[k]) / weights[k], tie(k)))), ('reserve10', hist[:90] + safe[:10] + [k for k in hist[90:] if k not in safe[:10]])]:
        keep = clip(order, amount)
        assert len(set(keep)) == len(keep)
        selected = sum((sum((D[j][k][1] for k in keep)) for j in feb))
        matched.append(dict(
            target=amount,
            policy=p,
            cases=len(keep),
            planned_fraction=sum((weights[k] for k in keep)),
            actual_fraction=selected / sum((c for j in feb for a, c in D[j].values())),
            hits=sum((len(loss[j] & set(keep)) for j in feb)),
            novel_hits=sum((len(blind[j] & set(keep)) for j in feb))))
dump('matched', matched)
print('mean baseline cost random100', s.mean((sum((D[j][k][1] for k in base)) for j in feb)) * 100 / len(base))
print('cross matching example', len([k for k in ids if D[22][k][0] and (not D[27][k][0])]))
print('baseline history grouping', [(n, sum((miss[k] == n for k in base)), sum((sum((miss[k] == n for k in loss[j])) for j in feb))) for n in range(4)])
print('zero-cost removal', sum((1 for j in feb for k in loss[j] & set(hist[:100]) if D[j][k][1] == 0)))

# Ordered prefix with no skipped tasks. Proxy for feedback, not wall clock.
early = []
for z in range(250):

    def h(k):
        return hashlib.sha256((f'aperture{z}/' + k).encode()).digest()
    for name in ['history', 'prior_cost', 'shuffle', 'risk_per_cost', 'any_fail', 'last_fail']:
        rule = {
            'any_fail': lambda k: (not miss[k], h(k)),
            'last_fail': lambda k: (D[16][k][0], h(k)),
            'history': lambda k: (-miss[k], h(k)),
            'prior_cost': lambda k: (-D[19][k][1], h(k)),
            'shuffle': h,
            'risk_per_cost': lambda k: (-(miss[k] + 1) / weights[k], h(k))}[name]
        order = sorted(base, key=rule) + sorted(set(ids) - set(base), key=h)
        for j in feb:
            i = next((q + 1 for q, k in enumerate(order) if k in loss[j]))
            early.append(dict(
                seed=z,
                policy=name,
                target=j,
                first=i,
                first8=int(i <= 8),
                first32=int(i <= 32),
                usd_through_first=sum((D[j][k][1] for k in order[:i])),
                usd_first8=sum((D[j][k][1] for k in order[:8]))))
dump('early', early)
print('Mean first position, first 8 hit fraction, first 32 hit fraction, cost to first loss, cost of first 8')
for p in ['history', 'prior_cost', 'shuffle', 'risk_per_cost', 'any_fail', 'last_fail']:
    t = [x for x in early if x['policy'] == p]
    print(p, [round(s.mean((x[k] for x in t)), 4) for k in ('first', 'first8', 'first32', 'usd_through_first', 'usd_first8')])

# τ² aggregate calculation only. No row data available.
tau = {'retail': (81.57894736842105, 71.78362573099416, 58.77192982456141), 'airline': (62.5, 55.33333333333332, 48), 'telecom': (95.83333333333334, 91.95906432748538, 85.08771929824562)}
print('Domain, P1 minus P2 in pp, conditional failure in %, P1 minus P4 in pp')
for domain, (p1, p2, p4) in tau.items():
    print(domain, round(p1 - p2, 3), round(100 * (1 - p2 / p1), 3), round(p1 - p4, 3))
print('All earlier successes baseline', sum((k in base and miss[k] == 0 for k in ids)))
print('Loss concentration excluding gpt5mini', sum((len(loss[j] & set(hist[:100])) for j in feb if j != 25)), sum((len(loss[j]) for j in feb if j != 25)))
