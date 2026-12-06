#!/usr/bin/env python3
"""v3.5 logic tests (synthetic inputs only; no toy sample is generated).

Checks the combined scan against a brute-force loop, the stage-1 threshold rule, the
ceiling gate, and the prediction and verdict rules including ties on the margins.
"""
import itertools
import numpy as np
import run_v35_prereg as R

PASS = []


def check(name, cond):
    PASS.append(bool(cond))
    print(f"{'PASS' if cond else 'FAIL'}  {name}")


def synth(n, rng, shift):
    m = R.v32.M_ALP
    return dict(z=np.zeros(n), m=rng.uniform(0, 3.5 * m, n), w=rng.uniform(0.5, 1.5, n),
                base=rng.uniform(0, 1, n) < 0.9), rng.normal(shift, 12, n), rng.normal(shift / 3, 4, n)


def brute(sig, bkg, lf_s, lf_c, lp_s, lp_c, grid):
    best = None
    for a, tf in enumerate(grid):
        for b, tp in enumerate(grid):
            for ms, mb in R.windows(sig, bkg):
                ks = sig['base'] & ms & (True if tf is None else lf_s >= tf) & (True if tp is None else lp_s >= tp)
                kb = bkg['base'] & mb & (True if tf is None else lf_c >= tf) & (True if tp is None else lp_c >= tp)
                lim = R.R33.endcap_sim.upper_limit(sig['w'][ks].sum(), bkg['w'][kb].sum())
                if best is None or lim < best[0] - 1e-15 * abs(best[0]):
                    best = (lim, tf, tp)
    return best


rng = np.random.default_rng(12345)
sig, lf_s, lp_s = synth(400, rng, 20.0)
bkg, lf_c, lp_c = synth(600, rng, 0.0)
lf_s[:5] = np.nan
c = R.scan2(sig, bkg, lf_s, lf_c, lp_s, lp_c)
# brute force on a reduced grid: restrict the vectorised scan the same way
sub = (None, -4.0, 0.0, 4.0, 8.0, 16.0, 25.0)
saved_grid, saved_tnum = R.GRID, R.TNUM
R.GRID = sub
R.TNUM = np.array([-np.inf if t is None else t for t in sub])
c_sub = R.scan2(sig, bkg, lf_s, lf_c, lp_s, lp_c)
R.GRID, R.TNUM = saved_grid, saved_tnum
b = brute(sig, bkg, lf_s, lf_c, lp_s, lp_c, sub)
check("combined scan equals brute force (limit)", abs(c_sub['limit'] - b[0]) <= 1e-12 * b[0])
check("combined scan equals brute force (thresholds, first in grid order)",
      (c_sub['t_f'], c_sub['t_p']) == (b[1], b[2]))
check("combined optimum on the full grid is not above the reduced-grid optimum",
      c['limit'] <= c_sub['limit'] * (1 + 1e-12))
s1 = R.scan1(sig, bkg, lf_s, lf_c)
check("t_p = None slice equals the one-dimensional scan", abs(c['slice_limit'] - s1['limit']) <= 1e-12 * s1['limit']
      and c['slice_t'] == s1['t'])

# stage-1 threshold rule
lp = np.array([5., 1., 1., 1., 3., 2., 7., -1., 0., 4.])
w = np.ones(10); base = np.ones(10, bool)
for eps in (0.99, 0.95, 0.90, 0.75, 0.5):
    t1, e1 = R.stage1_threshold(lp, w, base, eps)
    frac = lambda t: (lp >= t).mean()
    larger = [v for v in np.unique(lp) if v > t1 and frac(v) >= eps]
    check(f"stage-1 rule eps*={eps}: eps1 >= eps*, eps1 exact, threshold maximal",
          e1 >= eps and abs(e1 - frac(t1)) < 1e-12 and not larger)
t1, e1 = R.stage1_threshold(lp, w, base, 0.80)
check("stage-1 rule with ties: t1 = 1, eps1 = 0.8", t1 == 1.0 and abs(e1 - 0.8) < 1e-12)
base2 = base.copy(); base2[7] = False                     # excluded vertex is ignored
t1, e1 = R.stage1_threshold(lp, w, base2, 1.0)
check("stage-1 rule uses only base vertices", t1 == 0.0 and e1 == 1.0)
for n in (20, 100, 1000, 47391, 50000):                   # equal weights: exact integer boundary
    lpn = np.arange(n, dtype=float)[::-1].copy()
    for eps in R.EPS_TARGETS:
        t1, e1 = R.stage1_threshold(lpn, np.full(n, 0.1), np.ones(n, bool), eps)
        need = -((-int(round(eps * 1000)) * n) // 1000)
        check(f"stage-1 boundary n={n}, eps*={eps}: exactly ceil(eps* n) = {need} pass, eps1 >= eps*",
              int((lpn >= t1).sum()) == need and e1 >= eps)
lpw = np.array([0., 1., 2., 3.]); ww = np.array([0.05, 0.15, 0.3, 0.5])
t1, e1 = R.stage1_threshold(lpw, ww, np.ones(4, bool), 0.95)
check("stage-1 rule with unequal weights: boundary fraction 0.95 kept", t1 == 1.0 and abs(e1 - 0.95) < 1e-12)

# numerical tie between the one-dimensional scan and the t_p = None slice
rng2 = np.random.default_rng(1)
def mk(n):
    return dict(z=np.zeros(n), m=rng2.uniform(0, 3.5 * R.v32.M_ALP, n), w=np.full(n, 0.1), base=np.ones(n, bool))
sg, bk = mk(3000), mk(50)
lfs, lfc = rng2.uniform(-3, 0, 3000), rng2.uniform(-3, 0, 50)
a1 = R.scan1(sg, bk, lfs, lfc); c1 = R.scan2(sg, bk, lfs, lfc, lfs.copy(), lfc.copy())
check("tie case: None and -4 select the same vertices; slice limit equal to 1e-12",
      abs(c1['slice_limit'] - a1['limit']) <= 1e-12 * a1['limit'])
row = dict(comb_slice_dev=1e-15, comb_slice_same_t=False, ul_comb=1.0, ul_full=1.0,
           **{f'eps1_{e:.2f}': e for e in R.EPS_TARGETS}, **{'ffit_0.90': 0.1, 'ffit_0.95': 0.2, 'ffit_0.99': 0.9})
ok1, d1 = R.g1_check([dict(seed_i=0, rows=[row])])
check("G1 passes when only the tied threshold differs (limits equal)", ok1 and d1['slice_rows_with_other_tied_threshold'] == 1)
row2 = dict(row, comb_slice_dev=1e-6)
check("G1 fails when the slice limit differs by more than 1e-9", not R.g1_check([dict(seed_i=0, rows=[row2])])[0])


# prediction and verdict rules
def agg_ok(over=None):
    over = over or {}
    base_vals = {('M', 0): dict(gain_comb=0.002, **{'ffit_0.95': 0.08, 'rho2s_0.95': 1.001, 'ffit_0.99': 0.8},
                                gain_comb_TminusArm=0.01),
                 ('M', 200): {'pos_over_2s_0.95': 1.04, 'rho2s_0.95': 1.005, 'gain_comb': 0.003},
                 ('M', 400): {'ffit_step_0.95': 0.05},
                 ('M0', 200): {'gain_comb': 0.003, 'rho2s_0.95': 1.005, 'pos_over_2s_0.95': 1.04}}
    for (arm, x, k), val in over.items():
        base_vals.setdefault((arm, x), {})[k] = val
    return base_vals


def status(agg, gates_ok=True, g2_ok=True):
    p = R.evaluate_predictions(agg, gates_ok, g2_ok)
    return {q['id']: q['status'] for q in p}, p


st, p = status(agg_ok())
check("all predictions confirmed on a passing input", all(v == 'CONFIRMED' for v in st.values()))
g = dict(g0_passed=True, g1_passed=True, g2_passed=True)
check("verdict SUPPORTED when all Core confirmed", R.overall_verdict(g, p) == 'SUPPORTED')
for key, val, pid in ((('M', 0, 'gain_comb'), 0.01, 'C1'), (('M', 0, 'ffit_0.95'), 0.25, 'C2'),
                      (('M', 0, 'rho2s_0.95'), 1.01, 'C3'), (('M', 200, 'pos_over_2s_0.95'), 1.0, 'C4'),
                      (('M', 0, 'ffit_0.99'), 0.5, 'S1'), (('M', 400, 'ffit_step_0.95'), 0.0, 'S2'),
                      (('M', 200, 'rho2s_0.95'), 1.02, 'S3'), (('M', 0, 'gain_comb_TminusArm'), 0.0, 'D1'),
                      (('M', 200, 'gain_comb'), 0.01, 'D2'), (('M0', 200, 'gain_comb'), 0.01, 'S4'),
                      (('M0', 200, 'rho2s_0.95'), 1.02, 'S4'), (('M0', 200, 'pos_over_2s_0.95'), 1.0, 'S4')):
    st, _ = status(agg_ok({key: val}))
    check(f"tie on the {pid} margin is REFUTED", st[pid] == 'REFUTED')
st, p = status(agg_ok({('M', 0, 'gain_comb'): 0.05}))
check("C1 refuted alone -> PARTIAL", R.overall_verdict(g, p) == 'PARTIAL')
st, p = status(agg_ok({('M', 200, 'pos_over_2s_0.95'): 0.99}))
check("C4 refuted alone -> PARTIAL", R.overall_verdict(g, p) == 'PARTIAL')
st, p = status(agg_ok({('M', 0, 'ffit_0.95'): 0.4}))
check("C2 refuted -> NOT SUPPORTED", R.overall_verdict(g, p) == 'NOT SUPPORTED')
st, p = status(agg_ok({('M', 0, 'rho2s_0.95'): 1.03}))
check("C3 refuted -> NOT SUPPORTED", R.overall_verdict(g, p) == 'NOT SUPPORTED')
st, p = status(agg_ok({('M0', 200, 'rho2s_0.95'): 1.03}))
check("S4 refuted does not change a SUPPORTED verdict", st['S4'] == 'REFUTED' and R.overall_verdict(g, p) == 'SUPPORTED')
st, p = status(agg_ok({('M', 0, 'gain_comb'): float('nan')}))
check("non-finite Core input -> INDETERMINATE", st['C1'] == 'NOT EVALUABLE' and R.overall_verdict(g, p) == 'INDETERMINATE')
st, p = status(agg_ok(), gates_ok=False)
check("gate failure -> NOT EVALUATED", all(v == 'NOT EVALUATED' for v in st.values())
      and R.overall_verdict(dict(g0_passed=False, g1_passed=True, g2_passed=True), p).startswith('NOT EVALUATED'))
st, p = status(agg_ok(), g2_ok=False)
check("ceiling failure -> INDETERMINATE", all(v == 'NOT EVALUABLE' for v in st.values())
      and R.overall_verdict(dict(g0_passed=True, g1_passed=True, g2_passed=False), p).startswith('INDETERMINATE'))


# ceiling gate
def rows(n_bad, field):
    out = []
    for i in range(50):
        r = dict(arm='M', x=0, t_comb_f=20.0, t_comb_p=0.0, B_comb=1.0)
        for e in R.EPS_TARGETS:
            r.update({f't2s_{e:.2f}': 20.0, f'B2s_{e:.2f}': 1.0})
        if i < n_bad:
            r[field] = 100.0
        out.append(dict(seed_i=i, rows=[r]))
    return out


saved = R.ARMS, R.X_GRID
R.ARMS, R.X_GRID = ('M',), [0]
for field in ('t_comb_f', 't_comb_p', 't2s_0.95'):
    check(f"G2 passes with 2/50 at the ceiling ({field})", R.g2_check(rows(2, field))[0])
    check(f"G2 fails with 3/50 at the ceiling ({field})", not R.g2_check(rows(3, field))[0])
R.ARMS, R.X_GRID = saved

print(f"\n{sum(PASS)}/{len(PASS)} logic tests passed")
