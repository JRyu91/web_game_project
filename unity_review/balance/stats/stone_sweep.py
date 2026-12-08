"""v2 기준 강화석 드랍률 스윕(unique 기준, basic/rare 비율 유지 5:10:16). python3 stone_sweep.py N → r2_stone.csv"""
import sim, json, sys, csv
from compare import row
S = json.load(open('sets.json'))['v2']; N = int(sys.argv[1])
with open('r2_stone.csv', 'w', newline='') as f:
    w = None
    for u in [0.06, 0.08, 0.10, 0.13, 0.16, 0.20, 0.25]:
        st = {'basic': u*5/16, 'rare': u*10/16, 'unique': u}
        _, res = sim.batch(N, cap_h=120, **dict(S, stone=st))
        r = dict(stone_unique=u, **row('v2', 2.36, res))
        mx = sorted(max(x['we'], x['he'], x['ae']) for x in res)
        ae = sorted(x['ae'] for x in res); r['aenh_p50'] = ae[len(ae)//2]
        print(r, flush=True)
        if w is None: w = csv.DictWriter(f, fieldnames=list(r)); w.writeheader()
        w.writerow(r); f.flush()
