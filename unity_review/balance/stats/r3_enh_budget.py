"""만렙 누적 자원(v3b 시뮬 p50: 골드 14.64M, 강화석 12,196)의 1/3을 L100 무기에 x배 투입했을 때 강화 결과 분포. → r3_enh_budget.csv"""
import json, random, math, csv
d = json.load(open('../math/r3_set.json')); SUCC = d['EnhSucc']['proposed']
G0, S0, L = 14639552/3, 12196/3, 100
def press(mult, r):
    g, s, e, best = G0*mult, S0*mult, 0, 0
    while e < 25:
        t = e+1; m = 2 if t <= 4 else 6 if t <= 7 else 14 if t <= 10 else 30 if t <= 14 else 60
        sc, gc = math.ceil(m*(L/5+1)), round(40*(L+5)*m)
        if s < sc or g < gc: break
        s -= sc; g -= gc
        if r.random()*100 < SUCC[t]: e = t
        elif e < 4: pass
        elif e >= 15 and r.random() < .3: e = 0
        else: e -= 1
        best = max(best, e)
    return e, best
r = random.Random(7); rows = []
for mult in (1, 2, 10, 100):
    res = [press(mult, r) for _ in range(5000)]
    row = dict(budget_x=mult, **{f'best_ge{x}': round(sum(b >= x for _, b in res)/len(res), 4) for x in (12, 15, 20, 25)},
               **{f'final_ge{x}': round(sum(f >= x for f, _ in res)/len(res), 4) for x in (12, 15, 20, 25)})
    rows.append(row); print(row)
with open('r3_enh_budget.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
