"""Round 3 (final): v3 = v2 + scrum2 decisions 1-6. Writes r3_set.json first, then r3_tables.txt.
python3 r3.py
"""
import json, math, os, copy
import model as M, r2
HERE = os.path.dirname(os.path.abspath(__file__))
G = M.G
K, N_CAL, GEAR_CAP, C_ATK = 2.36, 10, 80, 0.85
TS_STAR, KILL_HEAL_MARGIN = 30.0, 1.5
STAGE_MULT = lambda t: 2 if t <= 4 else 6 if t <= 7 else 14 if t <= 10 else 30 if t <= 14 else 60   # CombatMath (unchanged)
TARGET = {12: 1.0, 15: 2.0, 20: 10.0, 25: 100.0}   # x cumulative resources (scrum2 #3)

class M3(r2.M2):
    def weapon(s, lv): return super().weapon(min(lv, GEAR_CAP))
    def gear_def(s, lv, e=0): return super().gear_def(min(lv, GEAR_CAP), e)

def build_atk_hp():
    base = M3(k=K, cap=N_CAL)
    hp, atk = {}, {}
    for m in G['Monsters'][:18]:
        t, L = m['tier'], m['minLv']
        hp[t] = M.rnd(r2.TTK_STAR[m['rank']] * base.dps(L, m['def']))
        L0 = max(1, L - N_CAL)                     # earliest spawn under cap N=10 (worst of 8/10)
        a = base.max_hp(L0) * M.MON_INT / (K * TS_STAR) * (100 + base.gear_def(L0)) / 100
        atk[t] = max(1, M.rnd(a * (C_ATK if t >= 13 else 1)))
    for t, b in r2.BOSS.items():
        m = G['Monsters'][t - 1]
        hp[t] = M.rnd(b['ttk'] * base.dps(b['L'], m['def']))
        atk[t] = M.rnd(base.max_hp(b['L']) * M.MON_INT / r2.BOSS_TS * (100 + base.gear_def(b['L'])) / 100)
    hp[21], atk[21] = 460000, 600
    return hp, atk

def solve_exp(hp, atk, cap):
    raw = {t: hp[t] * r2.EXP_G ** (t - 1) for t in range(1, 19)}
    mon = dict(hp=S(hp), atk=S(atk), exp={str(t): max(1, M.rnd(v)) for t, v in raw.items()})
    T = M3(k=K, cap=cap, mon=mon).summary()['hours']
    return {t: max(1, M.rnd(v * T / 28.0)) for t, v in raw.items()}

S = lambda d: {str(k): v for k, v in sorted(d.items())}

# ---- enhancement: succ tail search so E[cost(+k)] / E[cost(+12)] hits TARGET ratios ----
def enh_model(succ): return M.Model(succ=succ, destroy_p=0.3, destroy_from=15)
def enh_succ(x, y, z):
    # monotone non-increasing (PM r3 fix): +5..+12 linear 80->x, +13-15 = x, +16-20 = y, +21-25 = z, x>=y>=z
    head = [100, 100, 95, 90, 85] + [round(80 + (x - 80) * i / 7) for i in range(8)]
    return head + [x] * 3 + [y] * 5 + [z] * 5
def ratios(succ):
    m = enh_model(succ); base = m.enh(12)['stone_total']
    return {k: m.enh(k)['stone_total'] / base for k in (15, 20, 25)}
def fit():
    best = None
    for x in range(60, 81):
        y = min(range(30, x + 1), key=lambda y: abs(math.log(ratios(enh_succ(x, y, y))[20] / TARGET[20])))
        z = min(range(10, y + 1), key=lambda z: abs(math.log(ratios(enh_succ(x, y, z))[25] / TARGET[25])))
        r = ratios(enh_succ(x, y, z)); e = sum(math.log(r[k] / TARGET[k]) ** 2 for k in r)
        if best is None or e < best[0]: best = (e, x, y, z, r)
    return best

if __name__ == '__main__':
    v2 = json.load(open(os.path.join(HERE, 'r2_set.json')))
    hp, atk = build_atk_hp()
    exp = solve_exp(hp, atk, cap=9)                 # middle of N=8..10
    for t, x in {19: 33000, 20: 94000, 21: 500000}.items(): exp[t] = x
    gold = {int(k): v for k, v in v2['monsters']['gold']['proposed'].items()}
    # coarse grid first (step 2) is slow-ish in pure python; restrict by monotone search
    err, a, b, c, rr = fit()
    succ = enh_succ(a, b, c); assert all(p >= q for p, q in zip(succ, succ[1:]))
    em = enh_model(succ)
    st12 = em.enh(12)['stone_total']
    # stone drop: cumulative stones to Lv100 = 3 slots x E[stones +12 @L100]  (ratio 1.0)
    mon = dict(hp=S(hp), atk=S(atk), exp=S(exp), gold=S(gold))
    sm = M3(k=K, cap=9, mon=mon).summary()
    amount = lambda m: math.ceil((min(m['minLv'] // 5 * 5, 100)) / 5 + 1)
    w_rank = {'basic': 1.0, 'rare': 2.0, 'unique': 3.2}             # keeps v2 5/10/16 shape
    stones_per_unit = 0.0
    for r in sm['rows']:
        P = M3(k=K, cap=9, mon=mon).pool(r['lv']); W = sum(x['weight'] for x in P)
        per_kill = sum(x['weight'] * w_rank[x['rank']] * amount(x) for x in P) / W
        stones_per_unit += per_kill * r['kph'] * r['hours']
    p_basic = 3 * st12 / stones_per_unit
    stone_p = {k: round(p_basic * v, 4) for k, v in w_rank.items()}
    # kill heal: per-kill heal >= MARGIN * damage per kill cycle, worst level, k=3 (scrum2 #5 stress)
    worst = 0
    for kk in (K, 3):
        for r in M3(k=kk, cap=10, mon=mon).summary()['rows']:
            worst = max(worst, max(r['tpk'], M.SPAWN_INT) / r['Ts'])
    kill_heal = math.ceil(KILL_HEAL_MARGIN * worst * 100) / 100

    v3 = copy.deepcopy(v2)
    v3['_doc'] = "math r3 final set v3 = v2 + scrum2 #1-6. Model math/r3.py. Gear: hunting cap L80, boss drops L85-100."
    for f, d in (('hp', hp), ('atk', atk), ('exp', exp), ('gold', gold)): v3['monsters'][f]['proposed'] = S(d)
    v3['spawn_cap_offset'] = {"current": 20, "proposed": [8, 10], "where": "MonsterSpawner cap = playerLv + N; PM picks after sim",
                              "note": "atk calibrated at minLv-10 (safe for both)"}
    v3['c_zone_atk_mult'] = {"value": C_ATK, "note": "already applied in monsters.atk t13-18"}
    v3['hunting_gear_cap'] = {"current": 100, "proposed": 80}
    v3['boss_gear_drop'] = {"19": [85, 90], "20": [90, 100], "21": [100, 100], "split": "weapon 50 / armor(helmet|armor) 50"}
    v3['EnhSucc'] = {"current": G['EnhSucc'], "proposed": succ}
    v3['destroy'] = {"current": {"from_current_level": 7, "p": 0.5}, "proposed": {"from_current_level": 15, "p": 0.3}}
    v3['enhance_stone_drop'] = {"current": None, "proposed": {"p": stone_p, "amount": "ceil(dropLevel/5+1)"},
                                "note": "cumulative stones at Lv100 = 3 x E[stones to +12 on L100 item]"}
    v3['kill_heal_pct_maxhp'] = {"current": 0, "proposed": kill_heal, "note": "1.5 x worst (damage per kill / maxHP), k<=3, N=10"}
    v3['enh_cost_formula'] = "unchanged: stage mult 2/6/14/30/60, gold 40*(L+5)*m, stones ceil(m*(L/5+1))"
    json.dump(v3, open(os.path.join(HERE, 'r3_set.json'), 'w'), ensure_ascii=False, indent=1)
    print('r3_set.json saved', a, b, c, rr, stone_p, kill_heal)

    # ---------- tables ----------
    out = [f"fit monotone: +5..+12 80->{a}, +13-15={a}, +16-20={b}, +21-25={c}; ratio vs +12: {rr}"]
    out.append('\n## enhancement cost table (L100 item, per item)\n| +k | succ(k) | P(1 run, no destroy) | E[attempts] | E[destroys] | E[gold] | E[stones] | x cumulative (3 items to +12 = 1) |\n|---|---|---|---|---|---|---|---|')
    for k in range(1, 26):
        e = em.enh(k)
        out.append(f"| +{k} | {succ[k]} | {e['p_run']:.3g} | {e['att_total']:,.1f} | {e['destroyed']:.3g} | {e['gold_total']:,.0f} | {e['stone_total']:,.0f} | {e['stone_total'] / st12:.3g} |")
    gold_cum = sm['gold']
    out.append(f"\ncumulative gold Lv1-100 (N=9): {gold_cum:,.0f}; 3 x E[gold +12] = {3 * em.enh(12)['gold_total']:,.0f} -> gold not binding if ratio<1: {3 * em.enh(12)['gold_total'] / gold_cum:.2f}")
    out.append('\n## v3 summary\n| N | k | hours | A/B/C | min T_s mix (no heal, no pot) | min T_s top | max s/kill |\n|---|---|---|---|---|---|---|')
    for n in (8, 10):
        for kk in (K, 3):
            s = M3(k=kk, cap=n, mon=mon).summary()
            out.append(f"| {n} | {kk} | {s['hours']:.1f} | {s['zone']['A']:.1f}/{s['zone']['B']:.1f}/{s['zone']['C']:.1f} | {s['Ts_min']:.0f} | {s['Ts_top_min']:.0f} | {s['tpk_max']:.1f} |")
    out.append(f"\nkill heal = {kill_heal:.2f} of max HP per kill (worst damage/kill ratio {worst:.3f})")
    m = M3(k=K, cap=9, mon=mon)
    out.append('\n## bosses (k=1, 3 potions)')
    for t, L, gl in ((19, 60, 60), (20, 85, 80), (21, 100, 80), (21, 100, 90), (21, 100, 100)):
        b = m.M[t - 1]
        u = M.Model(); dps = u.dps(gl, b['def']); D = u.gear_def(gl)   # uncapped: boss-drop gear
        inc = M.mit(b['atk'], D) / M.MON_INT
        out.append(f"- t{t} Lv{L} gear L{gl}: TTK {b['hp'] / dps:.0f}s, survive {m.max_hp(L) / inc:.0f}s / {2.5 * m.max_hp(L) / inc:.0f}s with pots")
    open(os.path.join(HERE, 'r3_tables.txt'), 'w').write('\n'.join(out)); print('\n'.join(out))
