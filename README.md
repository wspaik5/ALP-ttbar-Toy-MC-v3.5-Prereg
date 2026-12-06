# ALP-ttbar Toy MC v3.5 — Pre-Registration

**Combined and Two-Stage Discriminators with the Measured Fit Term: Sensitivity and a Toy Cost Proxy**

- DOI: [10.5281/zenodo.24857386](https://doi.org/10.5281/zenodo.24857386)
- Predecessor: v3.4 post-registration, [10.5281/zenodo.24827079](https://doi.org/10.5281/zenodo.24827079)
- Date: 2026-12-05
- Author: W. S. Paik (Independent Researcher, Auckland, New Zealand)

A toy Monte Carlo study (displaced ALP → e⁺e⁻ in tt̄), not a detector simulation.

## Why v3.5

v3.4 found that, with the fit term computed from the measured vertex position, the full material tag λ keeps a better toy UL proxy than position-only trimming with λ_pos at every overlay strength (R_UL^M(0) = 1.0338, verdict SUPPORTED). Two uses of the position channel were left untested:

- a **combined discriminator** that rejects a vertex flagged by either channel (v3.4 future directions);
- a **two-stage scheme**: a cheap λ_pos pre-selection, then the full fit only on the survivors (the practical and economic question of v3.1 §7.12).

v3.5 tests both on the v3.4 samples (arms T, M, M0; seeds 50–99; x ∈ {0, 25, 50, 100, 200, 400}; v3.4 threshold grid).

- **Combined:** accept if λ ≥ t_f and λ_pos ≥ t_p, with (t_f, t_p) scanned on the v3.4 grid. Gain g_comb = UL_full / UL_comb − 1 (≥ 0 by construction).
- **Two-stage:** stage 1 keeps λ_pos ≥ t1, with t1 set so that at least ⌈ε*·n⌉ of the n base signal vertices pass (ε* = 0.99, 0.95, 0.90; integer rule, so ε1 ≥ ε* and can exceed it through discreteness and ties); stage 2 applies the full tag to the survivors.
- **Cost proxy:** f_fit is the fraction of conversion candidates that pass stage 1 and would still need the full vertex fit. It is not a CPU time.

## No pilot

No combined or two-stage quantity has been computed on any registered seed before freezing. The predictions rest on:

- the published v3.4 results (`v34_prereg_per_seed.csv`, unchanged, MD5-verified);
- an analytic calculation with the frozen tag formula that generates no toy sample (`analytic_expectations_v35.py`).

The analytic cost curve is a cliff. At a 1% stage-1 signal loss about 83% of the fits remain; at a 5% loss about 5% remain (x = 0). The reason is that signal falling inside a material band is indistinguishable from a conversion in λ_pos.

## Gates and predictions

| ID | Tier | Criterion (arm M unless stated; means over 50 seeds) |
|---|---|---|
| G0 | Gate | Reproduces the published v3.4 per-seed rows exactly (relative 1e-9; thresholds identical) |
| G1 | Gate | t_p = None slice equals the full tag in UL proxy (relative 1e-9; the threshold may differ only at a numerical tie); UL_comb ≤ UL_full; ε1 ≥ ε*; f_fit ordered in ε* |
| G2 | Gate | At most 5% of seeds (≤ 2 of 50), for each arm and x, with B > 0 and the optimum at the ceiling: t_f or t_p = 100 (combined), t_f = 100 (two-stage) |
| C1 | Core | g_comb(x = 0) < 0.01 |
| C2 | Core | f_fit(ε* = 0.95, x = 0) < 0.25 |
| C3 | Core | UL_2s(0.95) / UL_full < 1.01 at x = 0 |
| C4 | Core | UL_pos / UL_2s(0.95) > 1 at x = 200 |
| S1 | Secondary | f_fit(0.99, x = 0) > 0.5 |
| S2 | Secondary | f_fit(0.95, 400) − f_fit(0.95, 0) > 0 |
| S3 | Secondary | UL_2s(0.95) / UL_full < 1.02 at x = 200 |
| S4 | Secondary | Arm M0 at x = 200 (M and M0 are identical at x = 0): g_comb < 0.01, UL_2s(0.95)/UL_full < 1.02, UL_pos/UL_2s(0.95) > 1 |
| D1 | Diagnostic | g_comb^T(0) − g_comb^M(0) > 0 (paired) |
| D2 | Diagnostic | g_comb(x = 200) < 0.01 |

A value equal to a margin counts as REFUTED. The overall verdict is decided in this order:

- NOT EVALUATED if G0 or G1 fails.
- INDETERMINATE if G2 fails, or if any of C1–C4 is not evaluable.
- NOT SUPPORTED if C2 or C3 is refuted.
- SUPPORTED if C1–C4 are all confirmed.
- PARTIAL otherwise.

## Pre-freeze checks

- **G0 on the registered seeds (closure mode):** 900 rows, 0 mismatches, maximum relative deviation 0. It computes only the full tag and λ_pos (published v3.4 values).
- **Smoke test (pre-freeze seed 0):** PASS. Pass/fail only; no metric printed or written.
- **Decision-logic tests:** all 58 synthetic cases PASS, including a brute-force check of the combined scan.
- **Data at freeze:** no combined or two-stage output exists for seeds 50–99.

## Files

| File | Content |
|---|---|
| `ALP-ttbar_Toy-MC_v3.5_Pre-Registration_..._2026-12-05.pdf` | Pre-registration document |
| `run_v35_prereg.py` | Registered runner (`--closure`, `--smoke`) |
| `analytic_expectations_v35.py`, `.json`, `_output.txt` | Analytic expectation (no toy sample) |
| `logic_tests_v35.py`, `logic_tests_v35_output.txt` | Decision-logic tests |
| `v35_prefreeze_closure.json`, `closure_run.log`, `smoke_run.log` | Pre-freeze G0 run and smoke test |
| `generate_v35_prereg.py` | PDF generator |
| `v34_prereg_per_seed.csv` | Published v3.4 registered per-seed results (reference for G0) |
| `run_v34_prereg.py`, `run_v33_prereg.py`, `fitterm_v33.py` | Unchanged v3.4 and v3.3 modules (MD5-verified) |
| `run_v32_prereg.py`, `pileup_v32.py`, `v32_prereg_per_seed.csv` | Unchanged v3.2 modules and reference data (MD5-verified) |
| `frozen/` | `endcap_sim.py`, `mtag_v24.py`, `mtag_v22.py` (MD5-verified, unchanged since v3.0) |

## Reproduce

```
pip install numpy scipy matplotlib reportlab
python run_v35_prereg.py --closure   # gate G0 only (full tag and lambda_pos)
python run_v35_prereg.py             # full registered run (after publication; about 7 min on 2 cores)
```

## MD5

```
7daa81b2723a1c13df68ee69b428c2d0  frozen/endcap_sim.py
39451a2189d71ec4a9d5990eacb54c6e  frozen/mtag_v24.py
a687701efe4476a999e27b32341c8c39  frozen/mtag_v22.py
51e2c30b8e1def3406c2d1864024d42a  run_v34_prereg.py
67444f7365bf1d6f2375a4cae515c9a1  run_v33_prereg.py
c80d86b3a01469ac8c8edd3104b2f4f2  fitterm_v33.py
c6b7c539ffcaa6fa348953913330dfe4  run_v32_prereg.py
86c676c5600ce758d711be87b880bb4a  pileup_v32.py
bde41591685eeb83ae2201b8327fd635  v34_prereg_per_seed.csv
79950becaef018b35be41a5cea174c26  v32_prereg_per_seed.csv
a748663ac862f0180b2de29888a7e784  run_v35_prereg.py
```

PDF SHA-256: `0ba1b88dcc82e5baece5b4e4a5b263189a0dcfc9d4350ec2c4affb3a018fde95`

## License

Text and figures: CC BY 4.0. Code: MIT.
