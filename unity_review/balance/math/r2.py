"""Round 2: verify stats r1 set P with the closed-form model, build unified set v2 -> r2_set.json.
python3 r2.py   (writes r2_set.json first, then prints checks to r2_checks.txt)
"""
import json, math, os, copy
import model as M
HERE = os.path.dirname(os.path.abspath(__file__))
G = M.G

class M2(M.Model):
    """Model + round-2 knobs: k engaged, HP_PER_LV, gear def mult, spawn cap, xp coef, per-tier monster tables."""
    def __init__(s, k=2.36, hp_per_lv=16, def_mult=1.0, cap=20, xp_coef=30, mon=None, gear_lag=0, **kw):
        super().__init__(**kw)
        s.k, s.hpl, s.dm, s.cap, s.xc, s.lag = k, hp_per_lv, def_mult, cap, xp_coef, gear_lag
        if mon:
            for m in s.M:
                for f in ('hp', 'atk', 'exp', 'gold'):
                    if f in mon and str(m['tier']) in mon[f]: m[f] = mon[f][str(m['tier'])]
    def max_hp(s, lv): return M.rnd(60 + s.hpl * lv)
    def xp_to(s, lv): return round(s.xc * lv * lv * (1.05 ** (lv - 70) if lv > 70 else 1))
    def gear_def(s, lv, e=0): return M.rnd(super().gear_def(max(0, lv - s.lag), e) * s.dm)
    def zone_for(s, lv): return 'A' if lv < 29 else 'B' if lv < 57 else 'C'   # PM: highest zone with Lv >= zone min minLv
    def pool(s, lv):
        z = M.ZONES[s.zone_for(lv)]
        p = [m for m in s.M if m['tier'] in z and m['minLv'] <= lv + s.cap]
        return p or [min((m for m in s.M if m['tier'] in z), key=lambda m: m['minLv'])]
    def level_stats(s, lv, e=0):
        P = s.pool(lv); W = sum(m['weight'] for m in P); L = max(1, lv - s.lag)
        tpk = sum(m['weight'] * (m['hp'] / s.dps(L, m['def'], e) + M.OVERHEAD) for m in P) / W
        te = max(tpk, M.SPAWN_INT)
        xpk = sum(m['weight'] * m['exp'] for m in P) / W
        gpk = sum(m['weight'] * m['gold'] * 1.1 for m in P) / W
        D = s.gear_def(lv, e); hp = s.max_hp(lv)
        inc = s.k * sum(m['weight'] * M.mit(m['atk'], D) for m in P) / W / M.MON_INT
        top = max(P, key=lambda m: m['atk'])
        inc_top = s.k * M.mit(top['atk'], D) / M.MON_INT
        return dict(lv=lv, zone=s.zone_for(lv), tpk=tpk, xph=3600 * xpk / te, gph=3600 * gpk / te, kph=3600 / te,
                    hp=hp, D=D, Ts=hp / inc, Ts_top=hp / inc_top, top=top['tier'], hours=s.xp_to(lv) / (3600 * xpk / te))
    def summary(s, e=0):
        rows = [s.level_stats(l, e) for l in range(1, 100)]
        z = {q: sum(r['hours'] for r in rows if r['zone'] == q) for q in 'ABC'}
        return dict(hours=sum(r['hours'] for r in rows), zone=z, Ts_min=min(r['Ts'] for r in rows),
                    Ts_top_min=min(r['Ts_top'] for r in rows), tpk_max=max(r['tpk'] for r in rows),
                    gold=sum(r['gph'] * r['hours'] for r in rows), rows=rows)

# ---------- v2 construction ----------
K = 2.36            # stats r2: MaxAlive14 * 13u chase span / 77u map (agrees with my code read)
CAP = 5
TTK_STAR = {'basic': 3.0, 'rare': 4.0, 'unique': 5.0}   # s, single target at L=minLv with appropriate +0 gear
TS_STAR = 30.0      # s, no-potion survival vs K engaged copies at L = minLv - CAP
EXP_G = 1.05        # per-tier exp/hp premium -> strict incentive to move up
BOSS = {19: dict(L=60, ttk=90), 20: dict(L=85, ttk=90)}  # t21 fixed by spec (460k/600)
BOSS_TS = 50.0      # s, boss alone (k=1), no potion -> with 3 potions 125s ~ 1.4x TTK 90s (tension)

def build_v2():
    base = M2(k=K, cap=CAP)
    hp, atk, exp, gold = {}, {}, {}, {}
    for m in G['Monsters'][:18]:
        t, L = m['tier'], m['minLv']
        hp[t] = M.rnd(TTK_STAR[m['rank']] * base.dps(L, m['def']))
        L0 = max(1, L - CAP)
        atk[t] = max(1, M.rnd(base.max_hp(L0) * M.MON_INT / (K * TS_STAR) * (100 + base.gear_def(L0)) / 100))
    for t, b in BOSS.items():
        m = G['Monsters'][t - 1]
        hp[t] = M.rnd(b['ttk'] * base.dps(b['L'], m['def']))
        atk[t] = M.rnd(base.max_hp(b['L']) * M.MON_INT / BOSS_TS * (100 + base.gear_def(b['L'])) / 100)
    hp[21], atk[21] = 460000, 600
    # exp = r * hp * EXP_G^(t-1); r solved so Lv1->100 = 28h (bisection, linear in r so one step suffices)
    raw = {t: hp[t] * EXP_G ** (t - 1) for t in range(1, 19)}
    trial = M2(k=K, cap=CAP, mon=dict(hp={str(t): v for t, v in hp.items()}, atk={str(t): v for t, v in atk.items()},
                                      exp={str(t): max(1, M.rnd(raw[t])) for t in raw}))
    r = trial.summary()['hours'] / 28.0   # hours ∝ 1/exp -> exp *= T_trial/28
    for t in range(1, 19):
        exp[t] = max(1, M.rnd(raw[t] * r))
        gold[t] = max(1, M.rnd(G['Monsters'][t - 1]['gold'] * 3.0))   # keep gold/h ~ r1 level (see review)
    for t, x in {19: 33000, 20: 94000, 21: 500000}.items(): exp[t] = x
    for t, x in {19: 13000, 20: 36000, 21: 250000}.items(): gold[t] = x
    return hp, atk, exp, gold

def mon_cur(f): return {str(m['tier']): m[f] for m in G['Monsters']}

if __name__ == '__main__':
    hp, atk, exp, gold = build_v2()
    S = lambda d: {str(k): v for k, v in sorted(d.items())}
    v2 = {
        "_doc": "math r2 unified set v2. Every value to change: current -> proposed. Model: math/r2.py. Assumptions: k=2.36 engaged, appropriate gear floor(L/5)*5 warrior, zone = highest with Lv>=zone min minLv.",
        "monsters": {f: {"current": mon_cur(f), "proposed": S(d)} for f, d in (("hp", hp), ("atk", atk), ("exp", exp), ("gold", gold))},
        "monsters_unchanged": ["def", "weight", "minLv", "rank"],
        "spawn_cap_offset": {"current": 20, "proposed": 5, "where": "MonsterSpawner.SpawnOne cap = playerLv + X"},
        "drop_chance": {"current": {"basic": 0.05, "rare": 0.15, "unique": 0.45}, "proposed": {"basic": 0.10, "rare": 0.30, "unique": 0.90}, "src": "stats r1 P (agreed)"},
        "rolldrop_weapon_rule": {"current": "idx > cur || kind != cur", "proposed": "idx > cur (same kind only)", "src": "PM decision 1"},
        "EnhSucc": {"current": G['EnhSucc'], "proposed": M.PROP_SUCC},
        "destroy": {"current": {"from_current_level": 7, "p": 0.5}, "proposed": {"from_current_level": 15, "p": 0.3}},
        "enhance_stone_drop": {"current": None, "proposed": {"p": {"basic": 0.05, "rare": 0.10, "unique": 0.16}, "amount": "ceil(dropLevel/5+1)  (matches cost scaling L/5+1)"},
                               "note": "tuning param for stats; analytic target in r2_review.md sec 4"},
        "regen": {"current": {"REGEN_DELAY": 3, "REGEN_RATE": 0.02}, "proposed": {"REGEN_DELAY": 2, "REGEN_RATE": 0.05}, "note": "non-combat only; full refill in 20s between pulls"},
        "potion_price_gold": {"current": None, "proposed": "round(4 * (playerLv + 5)^1.5)", "note": "~ 20-40s of farming gold at any level (r2_review.md)"},
        "unchanged_explicit": {"XpToLevel_coef": 30, "HP_PER_LV": 16, "gear_def_mult": 1.0, "EnhPct": "same", "enh_cost": "same", "potions_start": 3},
    }
    json.dump(v2, open(os.path.join(HERE, 'r2_set.json'), 'w'), ensure_ascii=False, indent=1)
    print('r2_set.json saved')

    # ---------- checks (after saving) ----------
    out = []
    mon = {f: v2['monsters'][f]['proposed'] for f in ('hp', 'atk', 'exp', 'gold')}
    mk = lambda **kw: M2(cap=CAP, mon=mon, succ=M.PROP_SUCC, destroy_p=0.3, destroy_from=15, **kw)
    out.append('## v2 summary (k sensitivity, gear lag)')
    out.append('| k | gear lag | Lv1-100 h | A/B/C h | min T_s mix (s) | min T_s top (s) | max s/kill | gold total |\n|---|---|---|---|---|---|---|---|')
    for k in (1, 2, 2.36, 3):
        for lag in (0, 5):
            s = mk(k=k, gear_lag=lag).summary()
            out.append(f"| {k} | {lag} | {s['hours']:.1f} | {s['zone']['A']:.1f}/{s['zone']['B']:.1f}/{s['zone']['C']:.1f} | {s['Ts_min']:.0f} | {s['Ts_top_min']:.0f} | {s['tpk_max']:.1f} | {s['gold']:,.0f} |")
    m = mk(k=K); s = m.summary()
    out.append('\n## v2 per level (k=2.36)\n| Lv | zone | s/kill | kills/h | XP/h | gold/h | T_s mix | T_s top | h this lv | potion price | price / gold-per-min |\n|---|---|---|---|---|---|---|---|---|---|---|')
    for r in s['rows']:
        if r['lv'] in (1, 10, 20, 28, 29, 40, 56, 57, 70, 85, 99):
            pr = round(4 * (r['lv'] + 5) ** 1.5)
            out.append(f"| {r['lv']} | {r['zone']} | {r['tpk']:.2f} | {r['kph']:.0f} | {r['xph']:,.0f} | {r['gph']:,.0f} | {r['Ts']:.0f} | {r['Ts_top']:.0f} | {r['hours']:.2f} | {pr:,} | {pr / (r['gph'] / 60):.2f} |")
    # exp/s by zone at zone boundaries: incentive to move up
    out.append('\n## zone incentive: XP/h if staying in lower zone vs moving (k=2.36)')
    for lv, lo in ((29, 'A'), (57, 'B')):
        hi = m.level_stats(lv)['xph']; zf = m.zone_for
        m.zone_for = lambda l, z=lo: z; low = m.level_stats(lv)['xph']; m.zone_for = zf
        out.append(f"- Lv{lv}: stay {lo} {low:,.0f}/h vs move {hi:,.0f}/h -> x{hi / low:.2f}")
    # bosses
    out.append('\n## bosses (appropriate gear +0 / +10, k=1, 3 potions)')
    for t, L in ((19, 60), (20, 85), (21, 100)):
        b = m.M[t - 1]
        for e in (0, 10):
            ttk = b['hp'] / m.dps(L, b['def'], e); inc = M.mit(b['atk'], m.gear_def(L, e)) / M.MON_INT
            out.append(f"- t{t} at Lv{L} +{e}: TTK {ttk:.0f}s, survive {m.max_hp(L) / inc:.0f}s no pot / {2.5 * m.max_hp(L) / inc:.0f}s with 3 pots")
    # enhancement stones: analytic target for drop rate
    out.append('\n## enhance stones (v2 succ/destroy), per L100 item')
    for k in (10, 11, 12, 15, 20, 25):
        e = m.enh(k); out.append(f"- +{k}: E[stones] {e['stone_total']:,.0f}, E[attempts] {e['att_total']:,.0f}, P(run) {e['p_run']:.3g}")
    kills_90 = sum(r['kph'] * r['hours'] for r in s['rows'] if r['lv'] >= 90)
    need = 3 * m.enh(11)['stone_total']
    out.append(f"- kills Lv90-99: {kills_90:,.0f}; stones for 3 items to +11 = {need:,.0f}; amount per drop at L90-100 ~ 19-21 -> needed drop prob ~ {need / (kills_90 * 20):.3f} per kill (C unique)")
    # stats P verification
    out.append('\n## stats r1 set P re-computed in closed form')
    gP = copy.deepcopy(G)
    monP = {'exp': {str(x['tier']): M.rnd(x['exp'] * 1.2 ** (x['tier'] - 1)) for x in G['Monsters']},
            'atk': {str(x['tier']): M.rnd(x['atk'] * 0.35) for x in G['Monsters']}}
    for cap in (20, 5):
        sp = M2(k=2.36, hp_per_lv=32, def_mult=3, cap=cap, xp_coef=15, mon=monP).summary()
        out.append(f"- P (cap {cap}): {sp['hours']:.1f}h, A/B/C {sp['zone']['A']:.1f}/{sp['zone']['B']:.1f}/{sp['zone']['C']:.1f}, min T_s mix {sp['Ts_min']:.1f}s, top {sp['Ts_top_min']:.1f}s, max s/kill {sp['tpk_max']:.1f}")
        for lv in (1, 29, 57, 80, 99):
            r = sp['rows'][lv - 1]; out.append(f"  - Lv{lv} {r['zone']}: T_s {r['Ts']:.1f}s, s/kill {r['tpk']:.1f}")
    open(os.path.join(HERE, 'r2_checks.txt'), 'w').write('\n'.join(out)); print('\n'.join(out))
