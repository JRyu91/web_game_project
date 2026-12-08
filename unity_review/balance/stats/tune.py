"""제안 조합 탐색. python3 tune.py"""
import sim, sys
from statistics import median
B = dict(kind_lock=True, mon_atk=.35, hp_per_lv=32, drop_mult=2, gear_def=3)
combos = {f'B+g1.2+xp.5+gate{gt}': dict(B, exp_tier_g=1.2, xp_mult=.5, lv_gate=gt) for gt in [None, 5, 0]}
for k, ov in combos.items():
    p, res = sim.batch(20, cap_h=120, **ov); s = sim.summary(res)
    print(k, {a: round(b, 1) for a, b in s.items()}, 'lv', median(r['lv'] for r in res), 'zone', [r['zone'] for r in res][:3], flush=True)
