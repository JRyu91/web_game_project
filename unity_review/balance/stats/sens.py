"""민감도: 28h 시점 레벨 중앙값·사망/h. 한 번에 한 파라미터만 변경. python3 sens.py"""
import sim, csv
from statistics import median
N, CAP = 30, 28
cases = [('baseline', {}), ('mon_atk x0.5', dict(mon_atk=.5)), ('mon_hp x0.5', dict(mon_hp=.5)),
         ('xp_curve x0.5', dict(xp_mult=.5)), ('HP_PER_LV 16->32', dict(hp_per_lv=32)), ('gear_def x2', dict(gear_def=2)),
         ('drop_rate x2', dict(drop_mult=2)), ('attackers 2->1', dict(attackers=1)), ('stone_rate x2', dict(stone={k: v*2 for k, v in sim.BASE['stone'].items()})),
         ('weapon kind lock', dict(kind_lock=True)), ('rule greedy', dict(rule='greedy'))]
rows = []
for name, ov in cases:
    p, res = sim.batch(N, cap_h=CAP, **ov)
    lv = median(r['lv'] for r in res); dph = median(r['deaths'] for r in res)/CAP
    rows.append((name, lv, round(dph, 1), median(r['wi'] for r in res))); print(rows[-1], flush=True)
with open('r1_sens.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['case', 'lv_at_28h', 'deaths_per_h', 'weapon_tier_idx']); w.writerows(rows)
