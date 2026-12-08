"""Closed-form balance model (round 1). Reads gamedata_current.json (extracted from GameData.Generated.cs).
Usage: python3 model.py [current|proposed]   -> prints markdown tables.
Assumptions (A1-A7) are documented in r1_report.md.
"""
import json, math, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
G = json.load(open(os.path.join(HERE, 'gamedata_current.json')))

ATK_SPEED, MON_INT, SPAWN_INT, OVERHEAD = 1.5, 1.2, 1.2, 0.5   # A3: 0.5s walk/retarget per kill
SPAWN_CAP = 20         # MonsterSpawner: cap = playerLv + SPAWN_CAP
K_ENGAGED = 3          # A4: monsters hitting the player at once
POT_N, POT_HEAL = 3, 0.5
ZONES = {'A': range(1, 7), 'B': range(7, 13), 'C': range(13, 19)}

def rnd(x): return int(math.floor(x + 0.5))
def mit(raw, d): return max(1, rnd(raw * 100 / (100 + d)))
def fixed_atk(lv): return rnd(6 + 2 * lv)
def max_hp(lv): return rnd(60 + 16 * lv)
def xp_to(lv): return round(30 * lv * lv * (1.05 ** (lv - 70) if lv > 70 else 1))

class Model:
    def __init__(s, g=G, atk_mult=None, exp_mult=None, hp_mult=None, succ=None, pct=None, destroy_p=0.5, destroy_from=7,
                 boss_hp=460000, boss_atk=600):
        s.g = g; s.M = [dict(m) for m in g['Monsters']]
        for m in s.M:
            t = m['tier']
            if atk_mult: m['atk'] = rnd(m['atk'] * atk_mult.get(t, 1)) if isinstance(atk_mult, dict) else rnd(atk_mult(m))
            if exp_mult:
                c = exp_mult(t) if callable(exp_mult) else exp_mult
                m['exp'] = rnd(m['exp'] * c); m['gold'] = rnd(m['gold'] * c)   # gold scaled with exp: keeps total gold
            if hp_mult: m['hp'] = rnd(m['hp'] * hp_mult(t))
        s.succ = succ or g['EnhSucc']; s.pct = pct or g['EnhPct']
        s.dp, s.dfrom = destroy_p, destroy_from
        s.boss_hp, s.boss_atk = boss_hp, boss_atk

    # --- gear (A2: appropriate gear = tier floor(L/5)*5, warrior, same enh e on all) ---
    def weapon(s, lv): return [w for w in s.g['Swords'] if w['level'] <= lv // 5 * 5][-1]
    def gear_def(s, lv, e=0):
        g = lv // 5 * 5
        h = [x for x in s.g['Helmets'] if x['level'] <= g and x['cls'] in ('common', 'warrior')][-1]
        a = [x for x in s.g['Armors'] if x['level'] <= g and x['cls'] in ('common', 'warrior')][-1]
        p = 1 + s.pct[e] / 100
        return rnd(h['def'] * p) + rnd(a['def'] * p)

    def dps(s, lv, mdef, e=0):
        w = s.weapon(lv); p = 1 + s.pct[e] / 100
        rolls = range(w['dmgLo'], w['dmgHi'] + 1)
        basic = sum(mit(max(1, rnd(r * p)), mdef) for r in rolls) / len(rolls)
        avgw = sum(max(1, rnd(r * p)) for r in rolls) / len(rolls)
        sk = sum(mit(rnd((fixed_atk(lv) + avgw) * k['mult']), mdef) / k['cd']
                 for k in s.g['Skills'] if k['weapon'] == 'sword' and k['lv'] <= lv)
        return ATK_SPEED * basic + sk

    def zone_for(s, lv): return 'A' if lv < 29 else 'B' if lv < 57 else 'C'   # A1

    def pool(s, lv):
        z = ZONES[s.zone_for(lv)]
        p = [m for m in s.M if m['tier'] in z and m['minLv'] <= lv + SPAWN_CAP]
        return p or [min((m for m in s.M if m['tier'] in z), key=lambda m: m['minLv'])]

    def level_stats(s, lv, e=0):
        P = s.pool(lv); W = sum(m['weight'] for m in P)
        tpk = sum(m['weight'] * (m['hp'] / s.dps(lv, m['def'], e) + OVERHEAD) for m in P) / W
        tpk_eff = max(tpk, SPAWN_INT)
        xpk = sum(m['weight'] * m['exp'] for m in P) / W
        gpk = sum(m['weight'] * m['gold'] * 1.1 for m in P) / W         # roll 0.8~1.4 -> mean 1.1
        D = s.gear_def(lv, e); hp = max_hp(lv)
        inc_mix = K_ENGAGED * sum(m['weight'] * mit(m['atk'], D) for m in P) / W / MON_INT
        top = max(P, key=lambda m: m['atk'])
        inc_top = K_ENGAGED * mit(top['atk'], D) / MON_INT
        return dict(lv=lv, zone=s.zone_for(lv), tpk=tpk, xph=3600 * xpk / tpk_eff, gph=3600 * gpk / tpk_eff,
                    hp=hp, D=D, Ts_mix=hp / inc_mix, Ts_mix_pot=hp * (1 + POT_N * POT_HEAL) / inc_mix,
                    Ts_top=hp / inc_top, top=top['tier'], hours=xp_to(lv) / (3600 * xpk / tpk_eff))

    def leveling(s, e=0):
        rows = [s.level_stats(l, e) for l in range(1, 100)]
        return rows, sum(r['hours'] for r in rows)

    # --- enhancement Markov chain: states 0..k-1 transient, k success, destroy absorbing ---
    def enh(s, k, equip_lv=100):
        n = k  # unknowns E[i] (attempts), P[i] (reach k), C[i] (gold)
        import fractions
        def step(i):
            p = s.succ[i + 1] / 100; f = 1 - p
            if i < 4: fail = [(i, f)]
            else:
                if i >= s.dfrom: fail = [('X', f * s.dp), (i - 1, f * (1 - s.dp))]
                else: fail = [(i - 1, f)]
            return [(i + 1, p)] + fail
        def cost(t):
            m = 2 if t <= 4 else 6 if t <= 7 else 14 if t <= 10 else 30 if t <= 14 else 60
            return round(40 * (equip_lv + 5) * m), math.ceil(m * (equip_lv / 5 + 1))
        # Gauss-Seidel iteration (chain is small; converges since absorbing reachable)
        E = [0.0] * n; P = [0.0] * n; Cg = [0.0] * n; Cs = [0.0] * n
        for _ in range(200000):
            d = 0
            for i in range(n - 1, -1, -1):
                tr = step(i); gc, sc = cost(i + 1)
                e = 1; pr = 0; cg = gc; cs = sc
                for j, q in tr:
                    if j == 'X': continue
                    if j == k: pr += q; continue
                    e += q * E[j]; pr += q * P[j]; cg += q * Cg[j]; cs += q * Cs[j]
                d = max(d, abs(e - E[i]), abs(pr - P[i])); E[i], P[i], Cg[i], Cs[i] = e, pr, cg, cs
            if d < 1e-10: break
        p = P[0]
        return dict(k=k, p_run=p, att_run=E[0], att_total=E[0] / p if p else float('inf'),
                    gold_total=Cg[0] / p if p else float('inf'), stone_total=Cs[0] / p if p else float('inf'),
                    destroyed=(1 - p) / p if p else float('inf'))

    def boss_ttk(s, e=0, hp=None):
        return (hp or s.boss_hp) / s.dps(100, s.M[20]['def'], e)
    def boss_survive(s, e=0):
        inc = mit(s.boss_atk, s.gear_def(100, e)) / MON_INT
        return max_hp(100) * (1 + POT_N * POT_HEAL) / inc


def fmt_level(m, e=0, every=(1, 5, 10, 15, 20, 25, 28, 29, 35, 40, 45, 50, 56, 57, 60, 65, 70, 75, 80, 85, 90, 95, 99)):
    rows, tot = m.leveling(e)
    out = ['| Lv | 존 | 처치당(s) | XP/h | 골드/h | HP | 방어 | 생존(혼합,s) | 생존+포션(s) | 최고티어 t | 생존(최고티어,s) | 이 레벨 소요(h) |', '|' + '---|' * 12]
    for r in rows:
        if r['lv'] in every:
            out.append(f"| {r['lv']} | {r['zone']} | {r['tpk']:.2f} | {r['xph']:,.0f} | {r['gph']:,.0f} | {r['hp']} | {r['D']} | {r['Ts_mix']:.1f} | {r['Ts_mix_pot']:.1f} | {r['top']} | {r['Ts_top']:.1f} | {r['hours']:.3f} |")
    zone_h = {z: sum(r['hours'] for r in rows if r['zone'] == z) for z in 'ABC'}
    gold = sum(r['gph'] * r['hours'] for r in rows)
    out.append(f"\n**Lv1→100 총 {tot:.1f}h** (A {zone_h['A']:.1f} / B {zone_h['B']:.1f} / C {zone_h['C']:.1f}), 누적 골드 {gold:,.0f}")
    return '\n'.join(out), tot, gold

def fmt_enh(m, ks=(5, 8, 10, 12, 15, 18, 20, 22, 25)):
    out = ['| +k | 1회 런 성공확률 | 런당 시도 | 총 기대 시도(파괴 시 새 장비) | 기대 파괴 수 | 기대 골드(L100) | 기대 강화석(L100) |', '|' + '---|' * 7]
    for k in ks:
        r = m.enh(k)
        out.append(f"| +{k} | {r['p_run']:.3g} | {r['att_run']:.1f} | {r['att_total']:,.0f} | {r['destroyed']:,.1f} | {r['gold_total']:,.3g} | {r['stone_total']:,.3g} |")
    return '\n'.join(out)


def proposed():
    # see r1_report.md section 3 for derivations
    import copy
    g = copy.deepcopy(G)
    g['EnhSucc'] = PROP_SUCC
    def atk_new(m):
        if m['tier'] > 18: return m['atk']
        L = max(1, m['minLv'] - SPAWN_CAP); mm = Model(g)
        D = mm.gear_def(L); hp = max_hp(L)
        return hp * MON_INT / (K_ENGAGED * TARGET_TS) * (100 + D) / 100   # inverse of mitigate, T_s = TARGET_TS at entry
    return g, atk_new

TARGET_TS = 30.0   # s: no-potion survival vs K_ENGAGED copies of a tier at the earliest level it can spawn (minLv-20)
PROP_CAP = 5
PROP_SUCC = [100, 100, 95, 90, 85, 80, 75, 70, 65, 60, 55, 50, 45, 40, 35, 30, 45, 40, 36, 32, 28, 25, 22, 19, 16, 13]


if __name__ == '__main__':
    _t = Model(succ=[100] * 26).enh(10); assert abs(_t['att_total'] - 10) < 1e-9 and _t['p_run'] == 1   # self-check
    mode = sys.argv[1] if len(sys.argv) > 1 else 'current'
    if mode == 'current':
        m = Model()
        t, tot, gold = fmt_level(m); print(t); print(); print(fmt_enh(m)); print(f'누적 골드 대비: +k 기대골드 / 총골드 {gold:,.0f}')
        for k in (10,12,15,20,25): print(f'+{k}: {m.enh(k)["gold_total"]/gold:.3g}x')
        for e in (0, 10, 15):
            print(f"t21 HP460k Lv100 sword +{e}: TTK {m.boss_ttk(e):.0f}s, 생존(포션3) {m.boss_survive(e):.0f}s")
        print(f"t18 vs Lv100 best gear +0, 1마리: {max_hp(100) / (mit(1969, m.gear_def(100)) / MON_INT):.1f}s")
    else:
        SPAWN_CAP = PROP_CAP
        g, atk_new = proposed()
        base = Model(g, atk_mult=lambda mm: atk_new(mm))
        _, tot0 = base.leveling()
        c = tot0 / 28.0
        m = Model(g, atk_mult=lambda mm: atk_new(mm), exp_mult=lambda t: c if t <= 18 else 1, destroy_p=0.3, destroy_from=15)
        t, tot, gold = fmt_level(m); print(t); print(f"exp multiplier c = {c:.3f}"); print()
        print('| t | 이름 | atk 현재 | atk 제안 | exp 현재 | exp 제안 |\n|---|---|---|---|---|---|')
        for a, b in zip(G['Monsters'][:18], m.M[:18]):
            print(f"| {a['tier']} | {a['name']} | {a['atk']} | {b['atk']} | {a['exp']} | {b['exp']} |")
        print(); print(fmt_enh(m)); print(f'누적 골드 대비: +k 기대골드 / 총골드 {gold:,.0f}')
        for k in (10,12,15,20,25): print(f'+{k}: {m.enh(k)["gold_total"]/gold:.3g}x')
        for e in (0, 10, 15):
            print(f"t21 HP460k Lv100 sword +{e}: TTK {m.boss_ttk(e):.0f}s, 생존(포션3) {m.boss_survive(e):.0f}s")
