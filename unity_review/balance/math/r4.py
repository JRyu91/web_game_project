"""Round 4: v4 = r3_set + PM decisions; t21 re-derived. python3 r4.py -> r4_set.json (first), r4_checks.txt"""
import json, os, copy, math
import model as M, r3
HERE = os.path.dirname(os.path.abspath(__file__))
v4 = copy.deepcopy(json.load(open(os.path.join(HERE, 'r3_set.json'))))
P = v4['monsters']
# t21: L100 gear (uncapped), def unchanged 837; TTK(+0)=170s -> 2~3min band for +0..+12; survive(3 pots, +0) >= 1.2*TTK
u = M.Model(); D21 = 837; TTK0 = 170.0
hp21 = round(TTK0 * u.dps(100, D21, 0), -3)
inc_max = 2.5 * M.max_hp(100) / (1.2 * TTK0)                       # allowed mitigated dps
atk21 = math.floor(inc_max * M.MON_INT * (100 + u.gear_def(100)) / 100 / 10) * 10
for t in range(1, 19): P['exp']['proposed'][str(t)] = max(1, M.rnd(P['exp']['proposed'][str(t)] * 0.77))
P['hp']['proposed']['19'] = M.rnd(P['hp']['proposed']['19'] * 0.6)
P['hp']['proposed']['21'], P['atk']['proposed']['21'] = int(hp21), int(atk21)
v4['_doc'] = "math r4 set v4 = r3 + PM: N=8, normal exp x0.77, kill heal 5%, t20 drop 90/95/100, t19 hp x0.6, t21 re-derived (L100 gear, TTK 170s @+0)."
v4['spawn_cap_offset']['proposed'] = 8
v4['kill_heal_pct_maxhp']['proposed'] = 0.05
v4['boss_gear_drop']['20'] = [90, 95, 100]
v4['t21_note'] = "def 837 kept; spawn of t21 should require L100 gear equipped (otherwise random encounters at L80-90 gear are unwinnable)"
json.dump(v4, open(os.path.join(HERE, 'r4_set.json'), 'w'), ensure_ascii=False, indent=1)
out = [f"t21 hp {hp21:,.0f} atk {atk21} def {D21}"]
for gl in (80, 90, 95, 100):
    for e in (0, 12):
        dps = u.dps(gl, D21, e); inc = M.mit(atk21, u.gear_def(gl, e)) / M.MON_INT
        out.append(f"- gear L{gl} +{e}: TTK {hp21 / dps:.0f}s, survive {M.max_hp(100) / inc:.0f}s / {2.5 * M.max_hp(100) / inc:.0f}s pots")
mon = {f: P[f]['proposed'] for f in ('hp', 'atk', 'exp', 'gold')}
s = r3.M3(k=2.36, cap=8, mon=mon).summary(); s3 = r3.M3(k=3, cap=8, mon=mon).summary()
out.append(f"v4 normal-only hours {s['hours']:.1f} (sim adds boss exp; stats r3 p50 21.5h x 1/0.77 ~ 27.9h)")
w = max(max(r['tpk'], M.SPAWN_INT) / r['Ts'] for r in s3['rows'])
out.append(f"kill heal 5% vs worst damage/kill {w:.3f} (k=3,N=8) -> net drain {w - 0.05:.3f} maxHP/kill at worst level; T_s at worst ~ {1 / (w - 0.05) :.1f} kills")
b = r3.M3(k=1, cap=8, mon=mon); m19 = b.M[18]
out.append(f"t19 hp {m19['hp']}: TTK@Lv60 L60 gear {m19['hp'] / u.dps(60, m19['def']):.0f}s")
open(os.path.join(HERE, 'r4_checks.txt'), 'w').write('\n'.join(out)); print('\n'.join(out))
