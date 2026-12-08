"""r3: v3 세트 x spawn_cap(8,10) x k(2.36,3), N=200. python3 r3_grid.py N [set] → r3_grid.csv"""
import sim, json, sys, csv
from statistics import median
q = sim.q
N = int(sys.argv[1]); name = sys.argv[2] if len(sys.argv) > 2 else 'v3'
S = json.load(open('sets.json'))[name]
with open(f'r3_grid_{name}.csv', 'w', newline='') as f:
    w = None
    for cap in ((8,) if name in ('v4', 'v5') else (8, 10)):
        for k in ((2.36,) if name == 'v3b' else (2.36, 3.0)):
            _, res = sim.batch(N, cap_h=120, **dict(S, spawn_cap=cap, attackers=k))
            h = [r['hours'] for r in res]
            dzr = {z: sum(r['dz'].get(z, 0) for r in res)/max(1e-9, sum(r['tz'].get(z, 0) for r in res)/3600) for z in 'ABC'}
            bg = {L: [r['bossget'][L] for r in res if L in r['bossget']] for L in (85, 90, 95, 100)}
            bl = [b for r in res for b in r['bosslog']]
            fb = [r['hbest'] for r in res]; ff = [r['hfinal'] for r in res]
            row = dict(set=name, spawn_cap=cap, k=k, done=sum(r['done'] for r in res)/N,
                       p10=round(q(h, .1), 1), p50=round(q(h, .5), 1), p90=round(q(h, .9), 1),
                       deaths_run_p50=median(r['deaths'] for r in res),
                       **{f'deaths_h_{z}': round(v, 3) for z, v in dzr.items()},
                       **{f'getL{L}_p50h': (round(median(v), 1) if v else '') for L, v in bg.items()},
                       **{f'getL{L}_share': round(len(v)/N, 2) for L, v in bg.items()},
                       **{f'boss{t}_win': (round(sum(b[2] for b in bl if b[0] == t)/max(1, sum(1 for b in bl if b[0] == t)), 2)) for t in (19, 20, 21)},
                       **{f't21_win_L{L}': (lambda xs: f'{sum(xs)}/{len(xs)}')([b[2] for b in bl if b[0] == 21 and b[3] == L]) for L in (80, 85, 90, 95, 100)},
                       wtier_p50=median(r['wi'] for r in res),
                       gold_p50=round(median(r['res0'][0] for r in res)), stone_p50=round(median(r['res0'][1] for r in res)),
                       **{f'best_ge{x}': round(sum(v >= x for v in fb)/N, 3) for x in (12, 15, 20, 25)},
                       **{f'final_ge{x}': round(sum(v >= x for v in ff)/N, 3) for x in (12, 15, 20, 25)},
                       best_p50=q(fb, .5), best_p90=q(fb, .9), tries_p50=median(r['htries'] for r in res))
            print(row, flush=True)
            if w is None: w = csv.DictWriter(f, fieldnames=list(row)); w.writeheader()
            w.writerow(row); f.flush()
