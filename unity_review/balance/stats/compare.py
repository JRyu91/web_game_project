"""r2: 세트 비교 + k 민감도. python3 compare.py N [set...]  → r2_compare.csv (append)"""
import sim, json, sys, csv, os
from statistics import median
q = sim.q
def row(name, k, res):
    h = [r['hours'] for r in res]; we = [r['we'] for r in res]; n = len(res)
    mx = [max(r['we'], r['he'], r['ae']) for r in res]
    hrs = sum(sum(r['tband'].values()) for r in res)/3600
    return dict(set=name, k=k, done=sum(r['done'] for r in res)/n, p10=round(q(h,.1),1), p50=round(q(h,.5),1), p90=round(q(h,.9),1),
                deaths_per_h=round(sum(r['deaths'] for r in res)/hrs, 2), deaths_lv1_10_per_h=round(sum(r['dband'].get(0,0) for r in res)/max(1e-9,sum(r['tband'].get(0,0) for r in res)/3600),1),
                end_zone=max(set(r['zone'] for r in res), key=[r['zone'] for r in res].count), wtier_p50=median(r['wi'] for r in res),
                wenh_p50=q(we,.5), wenh_p90=q(we,.9), wenh_ge20=sum(x>=20 for x in we)/n, wenh_eq25=sum(x>=25 for x in we)/n,
                maxenh_p50=q(mx,.5), destroyed_p50=median(r['destroyed'] for r in res))
if __name__ == '__main__':
    N = int(sys.argv[1]); S = json.load(open('sets.json')); names = sys.argv[2:] or list(S)
    ks = [float(x) for x in os.environ.get('KS', '2.36').split(',')]
    new = not os.path.exists('r2_compare.csv')
    with open('r2_compare.csv', 'a', newline='') as f:
        w = None
        for nm in names:
            for k in ks:
                _, res = sim.batch(N, attackers=k, cap_h=int(os.environ.get('CAP', 200)), **S[nm])
                r = row(nm, k, res); print(r, flush=True)
                if w is None:
                    w = csv.DictWriter(f, fieldnames=list(r));
                    if new: w.writeheader()
                w.writerow(r); f.flush()
