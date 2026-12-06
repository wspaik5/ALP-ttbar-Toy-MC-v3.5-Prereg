#!/usr/bin/env python3
"""v3.5 Pre-Registration PDF generator.

Combined and Two-Stage Discriminators with the Measured Fit Term (v3.4 post-registration,
Section 8.1, and v3.1 Section 7.12). All numbers are read from v35_prefreeze_closure.json,
analytic_expectations_v35.json, logic_tests_v35_output.txt, smoke_run.log and the
published v3.4 per-seed file v34_prereg_per_seed.csv.
"""

import os, sys, io, json, re, csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table,
                                TableStyle, HRFlowable, KeepTogether, Image as RLImage)

_DIR = os.path.dirname(os.path.abspath(__file__))

PREREG_DOI = '10.5281/zenodo.24857386'
DATE = '2026-12-05'
V34_POST = '10.5281/zenodo.24827079'
V34_PRE = '10.5281/zenodo.24772514'
V33_POST = '10.5281/zenodo.24750810'

CL = json.load(open(os.path.join(_DIR, 'v35_prefreeze_closure.json')))
AN = json.load(open(os.path.join(_DIR, 'analytic_expectations_v35.json')))
_lt = open(os.path.join(_DIR, 'logic_tests_v35_output.txt')).read()
_m = re.search(r'(\d+)/(\d+) logic tests passed', _lt)
assert _m and _m.group(1) == _m.group(2), "logic tests did not all pass"
LT_N = int(_m.group(2))
assert 'PASS' in open(os.path.join(_DIR, 'smoke_run.log')).read().splitlines()[-1]
assert CL['g0']['passed'] and CL['g0']['n_mismatches'] == 0

# Published v3.4 registered values (seeds 50-99)
V34 = {}
with open(os.path.join(_DIR, 'v34_prereg_per_seed.csv')) as f:
    for r in csv.DictReader(f):
        V34.setdefault((r['arm'], int(r['x'])), []).append(r)


def v34(arm, x, key, fn=np.mean):
    return float(fn([float(r[key]) for r in V34[(arm, x)]]))


# ── Fonts and styles ──
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
for name, path in [
    ('DejaVu', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'),
    ('DejaVu-Bold', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'),
    ('DejaVu-Italic', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf'),
]:
    if os.path.exists(path):
        pdfmetrics.registerFont(TTFont(name, path))
FONT, FONTB, FONTI = 'DejaVu', 'DejaVu-Bold', 'DejaVu-Italic'
from reportlab.lib.fonts import addMapping
addMapping('DejaVu', 0, 0, 'DejaVu'); addMapping('DejaVu', 1, 0, 'DejaVu-Bold')
addMapping('DejaVu', 0, 1, 'DejaVu-Italic'); addMapping('DejaVu', 1, 1, 'DejaVu-Bold')

BLUE = HexColor('#2c5f8a'); GREY = HexColor('#888888'); LTGREY = HexColor('#dddddd')
WHITE = HexColor('#ffffff'); LTYELLOW = HexColor('#fff8e1')

sTitle = ParagraphStyle('Title', fontName=FONTB, fontSize=16, leading=20, textColor=BLUE,
                        alignment=TA_CENTER, spaceAfter=4*mm)
sSubTitle = ParagraphStyle('SubTitle', fontName=FONT, fontSize=10, leading=13, textColor=GREY,
                           alignment=TA_CENTER, spaceAfter=6*mm)
sH1 = ParagraphStyle('H1', fontName=FONTB, fontSize=13, leading=16, textColor=BLUE,
                     spaceBefore=8*mm, spaceAfter=3*mm, keepWithNext=1)
sH2 = ParagraphStyle('H2', fontName=FONTB, fontSize=11, leading=14, textColor=BLUE,
                     spaceBefore=5*mm, spaceAfter=2*mm, keepWithNext=1)
sBody = ParagraphStyle('Body', fontName=FONT, fontSize=9, leading=12, alignment=TA_JUSTIFY,
                       spaceAfter=2*mm)
sEq = ParagraphStyle('Eq', fontName=FONT, fontSize=9, leading=13, alignment=TA_CENTER,
                     spaceBefore=1*mm, spaceAfter=2*mm)
sBullet = ParagraphStyle('Bullet', fontName=FONT, fontSize=9, leading=12, leftIndent=10*mm,
                         spaceAfter=1.5*mm, alignment=TA_JUSTIFY)
sCaption = ParagraphStyle('Caption', fontName=FONTI, fontSize=8, leading=10, textColor=GREY,
                          spaceAfter=3*mm, alignment=TA_JUSTIFY)
sFooter = ParagraphStyle('Footer', fontName=FONTI, fontSize=7.5, leading=10, textColor=GREY,
                         alignment=TA_CENTER, spaceBefore=3*mm)
sBox = ParagraphStyle('Box', parent=sBody, backColor=LTYELLOW, borderPadding=4,
                      spaceBefore=2*mm, spaceAfter=4*mm)
sRef = ParagraphStyle('Ref', parent=sBody, alignment=TA_LEFT)
sTH = ParagraphStyle('TH', fontName=FONTB, fontSize=8, leading=10, textColor=WHITE)
sTD = ParagraphStyle('TD', fontName=FONT, fontSize=8, leading=10, alignment=TA_CENTER)
sTDL = ParagraphStyle('TDL', fontName=FONT, fontSize=8, leading=10, alignment=TA_LEFT)
sTDB = ParagraphStyle('TDB', fontName=FONTB, fontSize=8, leading=10, alignment=TA_CENTER)

lp = "λ<sub>pos</sub>"
lf = "λ"
d3 = "Δχ<super>2</super><sub>3D</sub>"
dL = "Δχ<super>2</super><sub>L</sub>"
dT = "Δχ<super>2</super><sub>T</sub>"
sz = "σ<sub>z</sub>"
zm = "z<sub>m</sub>"
RM = "R<super>M</super><sub>UL</sub>"
ULf = "UL<sub>full</sub>"
ULp = "UL<sub>pos</sub>"
ULc = "UL<sub>comb</sub>"
UL2 = "UL<sub>2s</sub>"
ffit = "f<sub>fit</sub>"
eps1 = "ε<sub>1</sub>"
epss = "ε*"
t1 = "t<sub>1</sub>"
tf = "t<sub>f</sub>"
tp = "t<sub>p</sub>"
f4 = lambda v: f"{v:.4f}"
f2 = lambda v: f"{v:.2f}"


def P(t, s=sBody):
    return Paragraph(t, s)


def make_table(header, rows, widths):
    t = Table([header] + rows, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), BLUE),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 0.4, LTGREY),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [WHITE, HexColor('#f7f9fc')]),
        ('TOPPADDING', (0, 0), (-1, -1), 2), ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
    ]))
    return t


def H(cells):
    return [P(c, sTH) for c in cells]


XG = [0, 25, 50, 100, 200, 400]
A0, A200, A400 = AN['0'], AN['200'], AN['400']


# ── Figure 1: analytic cost curve ──
def fig_cost():
    fig, ax = plt.subplots(1, 1, figsize=(6.4, 2.9), dpi=200)
    cols = {0: '#1f6fb4', 200: '#d0611a', 400: '#7b4fa0'}
    for x in (0, 200, 400):
        c = AN[str(x)]['curve']
        loss = 1 - np.array(c['eps1']); f = np.maximum(np.array(c['f_fit']), 1e-5)
        o = np.argsort(loss)
        ax.plot(100 * loss[o], f[o], '-', color=cols[x], lw=1.6, label=f'x = {x}')
        for e, mk in ((0.99, 'o'), (0.95, 's')):
            ax.plot(100 * (1 - AN[str(x)][f'q_eps1_{e}']), max(AN[str(x)][f'q_f_fit_{e}'], 1e-5), mk,
                    color=cols[x], ms=4.5, mfc='white', mew=1.3)
    ax.axhline(0.25, color='#888888', ls='--', lw=0.9)
    ax.text(9.8, 0.27, 'C2 limit (0.25)', fontsize=6.5, ha='right', color='#555555')
    ax.axhline(0.5, color='#888888', ls=':', lw=0.9)
    ax.text(9.8, 0.54, 'S1 limit (0.5)', fontsize=6.5, ha='right', color='#555555')
    ax.set_yscale('log'); ax.set_ylim(1e-4, 1.5); ax.set_xlim(0, 10)
    ax.tick_params(labelsize=6.5)
    ax.set_xlabel('stage-1 signal loss  1 − ε₁  (%)', fontsize=8)
    ax.set_ylabel('f_fit (fraction of conversions\nneeding the full fit)', fontsize=8)
    ax.set_title('Analytic expectation from the frozen tag formula (no toy sample); '
                 'circles ε* = 0.99, squares ε* = 0.95', fontsize=7.5, loc='left')
    ax.legend(fontsize=6.5, frameon=False, loc='lower left')
    ax.grid(alpha=0.25, lw=0.5)
    fig.tight_layout()
    buf = io.BytesIO(); fig.savefig(buf, format='png'); plt.close(fig); buf.seek(0)
    return buf


OUT_PDF = os.path.join(_DIR, 'ALP-ttbar_Toy-MC_v3.5_Pre-Registration_Combined-and-Two-Stage-'
                       'Discriminators-with-the-Measured-Fit-Term_2026-12-05.pdf')
doc = SimpleDocTemplate(OUT_PDF, pagesize=A4, leftMargin=20*mm, rightMargin=20*mm,
                        topMargin=18*mm, bottomMargin=18*mm,
                        title='ALP-ttbar Toy MC v3.5 Pre-Registration', author='W. S. Paik')
S = []
S.append(P("ALP → e<super>+</super>e<super>−</super> Toy MC v3.5 — Pre-Registration", sTitle))
S.append(P("Combined and Two-Stage Discriminators with the Measured Fit Term:<br/>"
           "Sensitivity and a Toy Cost Proxy",
           ParagraphStyle('SubMain', parent=sSubTitle, fontSize=11, leading=14, textColor=BLUE)))
S.append(P(f"W. S. Paik (Independent Researcher, Auckland, New Zealand)&nbsp;&nbsp;|&nbsp;&nbsp;"
           f"DOI: {PREREG_DOI}&nbsp;&nbsp;|&nbsp;&nbsp;{DATE}<br/>"
           f"Predecessor: v3.4 post-registration, DOI {V34_POST}", sSubTitle))
S.append(HRFlowable(width="100%", thickness=0.5, color=GREY))
S.append(Spacer(1, 4*mm))

# ── 1. Abstract ──
S.append(P("1. Abstract", sH1))
S.append(P(
    f"v3.4 (post-registration DOI {V34_POST}) found, with the longitudinal fit term computed from the "
    f"measured vertex position and on an extended threshold grid, that the full material tag {lf} keeps "
    f"a better toy upper-limit (UL) proxy than position-only trimming with {lp} at every overlay "
    f"strength ({RM}(0) = 1.0338, verdict SUPPORTED). Its future directions name two uses of the "
    f"position channel that remain untested: a combined discriminator that rejects a vertex flagged by "
    f"either channel, and the practical and economic question of v3.1 Section 7.12, whether a cheap "
    f"position-based pre-selection can reduce the number of full vertex fits without losing sensitivity."))
S.append(P(
    f"v3.5 tests both on the v3.4 samples. The <b>combined</b> discriminator accepts a vertex if "
    f"{lf} ≥ {tf} and {lp} ≥ {tp}, with ({tf}, {tp}) scanned on the v3.4 grid. The <b>two-stage</b> "
    f"scheme applies {lp} ≥ {t1} first, with {t1} set so that a fraction {epss} = 0.99, 0.95 or 0.90 of "
    f"the signal passes, and evaluates the full tag only on the survivors. The fraction of conversion "
    f"candidates that pass stage 1, {ffit}, is a toy proxy for the number of full fits required. It is "
    f"not a CPU time. Three gates and ten predictions (4 Core, 4 Secondary, 2 Diagnostic) are fixed below."))
S.append(P(
    f"<b>No pilot.</b> Following the first new direction of v3.4, no combined or two-stage quantity has "
    f"been computed on any registered seed before freezing. The predictions rest on the published v3.4 "
    f"results and on an analytic calculation with the frozen tag formula that uses no toy sample "
    f"(Section 4). Before freezing, only gate G0 was run on the registered seeds: it reproduces the "
    f"published v3.4 rows of the full tag and {lp} exactly ({CL['g0']['n_rows']} rows, "
    f"{CL['g0']['n_mismatches']} mismatches) and computes nothing new. A confirmation is therefore a "
    f"test of a prediction made without data on the tested quantities, and some predictions may fail.",
    sBox))

# ── 2. Motivation ──
S.append(P("2. Motivation and Context", sH1))
S.append(P("2.1 Where v3.4 Leaves the Position Channel", sH2))
v34rows = [
    [f"{RM}(x) = {ULp}/{ULf}", ", ".join(f"{v34('M', x, 'r_ul'):.4f}" for x in (0, 200, 400)) + " at x = 0, 200, 400"],
    ["Arm-M best full-tag cut (median)", ", ".join(f"{v34('M', x, 't_full', np.median):.0f}" for x in (0, 200, 400))
     + " at x = 0, 200, 400"],
    ["Best λ<sub>pos</sub> cut", "λ<sub>pos</sub> = 0 in every seed, arm and x"],
    ["Background left at the optimum (mean B)",
     f"full tag {v34('M', 0, 'B_full'):.2f} (x = 0), {v34('M', 200, 'B_full'):.2f} (x = 200); {lp}: 0.00 everywhere"],
    ["Upper-tail removal-set overlap",
     f"arm M {v34('M', 0, 'overlap'):.3f} (x = 0), {v34('M', 200, 'overlap'):.3f} (x = 200); arm T "
     f"{v34('T', 0, 'overlap'):.3f}, {v34('T', 200, 'overlap'):.3f}"],
]
S.append(make_table(H(["Quantity (v3.4 registered run, seeds 50–99)", "Value"]),
                    [[P(a, sTDL), P(b, sTDL)] for a, b in v34rows], [62*mm, 98*mm]))
S.append(P("Table 1. Published v3.4 values that the v3.5 predictions use (v34_prereg_per_seed.csv, "
           "included unchanged and MD5-verified).", sCaption))
S.append(P(
    f"Two features of Table 1 shape v3.5. First, both tags operate where the background left at the "
    f"optimum is below 2.25 events, so the UL proxy max(3, 2√B)/S equals 3/S and the comparison is "
    f"decided by signal efficiency. {RM}(0) = 1.0338 means that the full tag keeps about 3.4% more "
    f"signal than {lp} ≥ 0 at a similar, near-zero background. Second, with the measured fit term the "
    f"removal sets of the two channels overlap 18–28%, against 4–7% in the truth-based arm. Both "
    f"{lp} and the measured {dL} are functions of the measured position {zm} and its {sz}, so the two "
    f"channels share information in arm M that they did not share in arm T."))
S.append(KeepTogether([P("2.2 What v3.5 Adds", sH2), P(
    f"The samples, seeds, overlay, arms, trimming, mass windows, UL formula and threshold grid are those of "
    f"v3.4. v3.5 adds two selections built from the same {lf} and {lp} values, and a cost proxy. The "
    f"combined discriminator is the v3.4 Section 8.1 direction (union of rejections, measured fit term, "
    f"v3.4 grid). The two-stage scheme is the form that the v3.2 update of v3.1 Section 7.12 named as the "
    f"more plausible source of any saving: a fast position-based pre-selection followed by the fit, "
    f"\"which would itself need to be tested\". The economic question is put as a measurable trade-off: "
    f"at a stated signal loss in the pre-selection, how many full fits are avoided, and how much toy "
    f"sensitivity is lost.", sBox)]))

# ── 3. Design ──
S.append(P("3. Experimental Design", sH1))
S.append(P("3.1 Configuration (unchanged from v3.4)", sH2))
cfg = [
    ["Configuration", "E3: f = 0.25, η<sub>ref</sub> = 2.0, B = 3.8 T, 17-band endcap geometry; m<sub>a</sub> = 17 MeV"],
    ["Registered seeds", "i = 50–99 (50 seeds), data and pile-up seeds as in v3.2–v3.4"],
    ["Overlay axis", "x = s·μ<sub>PU</sub> ∈ {0, 25, 50, 100, 200, 400}, v3.2 overlay unchanged"],
    ["Threshold grid", "v3.4 grid: None, −4 … 80 (step 1), 82 … 100 (step 2); 96 values; maximum 100"],
    ["Trimming", "k = 1% from each tail of the tag distribution over base conversions"],
    ["UL proxy", "max(3, 2√B)/S, minimised over thresholds × 63 registered mass windows"],
    ["Frozen modules", "endcap_sim.py (7daa81b2…), mtag_v24.py (39451a21…), mtag_v22.py (a687701e…)"],
    ["Unchanged code", "run_v34_prereg.py (51e2c30b…), run_v33_prereg.py (67444f73…), fitterm_v33.py "
     "(c80d86b3…), run_v32_prereg.py (c6b7c539…), pileup_v32.py (86c676c5…)"],
    ["Reference data", "v34_prereg_per_seed.csv (bde41591…, published v3.4 registered run); "
     "v32_prereg_per_seed.csv (79950bec…)"],
    ["New code", "run_v35_prereg.py (runner), analytic_expectations_v35.py, logic_tests_v35.py"],
]
S.append(make_table(H(["Item", "Value"]), [[P(a, sTDL), P(b, sTDL)] for a, b in cfg], [34*mm, 126*mm]))

S.append(P("3.2 Arms", sH2))
arms = [
    ["M", f"measured {zm}", "v3.2 overlay incl. fit noise", "<b>Primary</b>"],
    ["M0", f"measured {zm}", "no fit noise", "Sensitivity to the ad hoc fit noise (S4, x = 200)"],
    ["T", "true z", "v3.2 overlay", "Descriptive control (D1); the unchanged v3.2 function"],
]
S.append(make_table(H(["Arm", f"{dL} input", "Overlay", "Role"]),
                    [[P(a, sTDB), P(b, sTD), P(c, sTDL), P(d, sTDL)] for a, b, c, d in arms],
                    [12*mm, 30*mm, 45*mm, 73*mm]))

S.append(P("3.3 Combined Discriminator", sH2))
S.append(P(f"accept  ⇔  {lf} ≥ {tf}  and  {lp} ≥ {tp},&nbsp;&nbsp;&nbsp; ({tf}, {tp}) ∈ v3.4 grid × v3.4 grid "
           f"(96 × 96)", sEq))
S.append(P(
    f"A vertex flagged by either channel is rejected (the union of the two rejection sets; the v3.1 "
    f"Section 7.4 text reads opposite to this intent, as noted in v3.3). The conversion trimming is that "
    f"of the full tag, so that {tp} = None reproduces the full tag exactly and the comparison isolates the "
    f"selection. {ULc} is the best UL proxy over all ({tf}, {tp}) pairs and mass windows. For each pair the "
    f"first minimising mass window is kept; among pairs with the same minimum, the first in grid order "
    f"({tf} outer) is selected. Comparisons are exact in floating point. Two thresholds that select the same "
    f"vertices (for example None and −4, since {lf} ≥ −3.35 for every vertex) give UL proxies that agree "
    f"only to the last bits, because the combined and one-dimensional scans add the weights in a different "
    f"order, and the two scans may then select different thresholds. G1 therefore compares the UL proxies, "
    f"not the selected thresholds, and records any such case. Because the pair ({tf}, None) is included, "
    f"{ULc} ≤ {ULf} by construction (checked in G1). The registered quantity is the gain"))
S.append(P(f"g<sub>comb</sub> = {ULf} / {ULc} − 1 &nbsp;(≥ 0)", sEq))

S.append(P("3.4 Two-Stage Scheme and Cost Proxy", sH2))
S.append(P(f"stage 1: {lp} ≥ {t1}({epss});&nbsp;&nbsp; stage 2: {lf} ≥ {tf} on stage-1 survivors;"
           f"&nbsp;&nbsp; {epss} ∈ {{0.99, 0.95, 0.90}}", sEq))
S.append(P(
    f"{t1}({epss}) is the largest value t such that the weighted fraction of base signal with {lp} ≥ t is "
    f"at least {epss}; it is a {lp} value of the signal sample, not a grid value. The toy signal has equal "
    f"weights, so the rule is applied in integers: at least ⌈{epss}·n⌉ of the n base signal vertices must "
    f"pass, which avoids rounding at the boundary. The achieved stage-1 efficiency {eps1} is at least "
    f"{epss}; it can exceed {epss} because the sample is discrete and because of ties in {lp}. It is set separately for each "
    f"seed, arm and x, as a trigger designer would set it from simulated signal. Stage 2 scans {tf} on the "
    f"v3.4 grid and the mass windows on the stage-1 survivors, with the full-tag trimming. The recorded "
    f"quantities are:"))
for t in [
    f"• {ffit}({epss}) = (number of base conversions with {lp} ≥ {t1}) / (number of base conversions), "
    f"before trimming: the fraction of background candidates for which the full vertex fit would still "
    f"have to be run. 1 − {ffit} is the toy saving.",
    f"• {eps1}({epss}): achieved stage-1 signal efficiency (base signal, no mass window).",
    f"• {UL2}({epss}): the best UL proxy of the two-stage selection; ρ<sub>2s</sub> = {UL2}/{ULf} is its "
    f"sensitivity cost relative to the full tag, and {ULp}/{UL2} its gain over {lp} alone, which needs no "
    f"fit at all.",
]:
    S.append(P(t, sBullet))
S.append(P(
    f"The two-stage selection is the combined selection with {tp} fixed to {t1}. It is reported "
    f"separately because {t1} is set by a signal-efficiency target rather than optimised, which is how a "
    f"pre-selection would be fixed in practice. The full-tag trimming uses {lf} on all conversions; it is "
    f"an analysis-level estimator step of this toy, kept fixed so that the comparison isolates the "
    f"pre-selection, and has no counterpart in a trigger."))

S.append(P("3.5 Gates", sH2))
gates = [
    ["G0", "Reproduction", f"For every arm, seed and x, this code path reproduces the published v3.4 "
     f"per-seed values {ULf}, {ULp}, best thresholds, S and B (relative 10<super>−9</super>; thresholds identical)."],
    ["G1", "Structure", f"The {tp} = None slice of the combined scan equals the full tag (relative "
     f"10<super>−9</super> in UL proxy; the selected threshold may differ only at a numerical tie, which is recorded); {ULc} ≤ {ULf}; {eps1} ≥ {epss} in every row; "
     f"{ffit}(0.90) ≤ {ffit}(0.95) ≤ {ffit}(0.99) in every row."],
    ["G2", "Ceiling", f"For every arm and x: the combined optimum with {tf} = 100 or {tp} = 100, and each "
     f"two-stage optimum with {tf} = 100, together with B &gt; 0, in ≤ 5% of seeds (≤ 2 of 50)."],
]
S.append(make_table(H(["ID", "Gate", "Criterion"]),
                    [[P(a, sTDB), P(b, sTD), P(c, sTDL)] for a, b, c in gates], [11*mm, 24*mm, 125*mm]))

# ── 4. Pre-freeze work ──
S.append(P("4. Pre-Freeze Work (Disclosed)", sH1))
S.append(P("4.1 Analytic Expectation for the Stage-1 Pre-Selection", sH2))
S.append(P(
    f"analytic_expectations_v35.py evaluates the frozen functions p<sub>conv</sub> and p<sub>sig</sub> of "
    f"mtag_v24.py on idealised populations, by numerical integration without random numbers and without "
    f"generating or reading any toy sample: signal with true z flat over the fiducial range and "
    f"{sz} = 1 mm within 50 mm of a band centre (3 mm elsewhere, the frozen E2 rule without its kinematic "
    f"term); conversions in each band with the frozen sequential conversion probability, uniform within the "
    f"band, {sz} = 1 mm; the v3.2 overlay scales {sz} by √(1 + 1.25 x/200). It applies the runner's "
    f"stage-1 rule on a 0.02-step threshold scan."))
an_rows = []
for x in XG:
    a = AN[str(x)]
    an_rows.append([P(str(x), sTDB),
                    P(f"{a['q_t1_0.99']:+.2f}".replace('-', '−'), sTD), P(f4(a['q_eps1_0.99']), sTD),
                    P(f"{a['q_f_fit_0.99']:.3f}", sTD),
                    P(f"{a['q_t1_0.95']:+.2f}".replace('-', '−'), sTD), P(f4(a['q_eps1_0.95']), sTD),
                    P(f"{a['q_f_fit_0.95']:.3f}", sTD)])
S.append(make_table(H(["x", f"{t1}(0.99)", f"{eps1}", f"{ffit}(0.99)", f"{t1}(0.95)", f"{eps1}", f"{ffit}(0.95)"]),
                    an_rows, [14*mm, 24*mm, 24*mm, 24*mm, 24*mm, 24*mm, 26*mm]))
S.append(P(
    f"Table 2. Analytic expectation (idealised populations, not the toy). At {epss} = 0.90 the stage-1 "
    f"threshold lies above {lp} = 1 at every x and {ffit} is below 0.004; the analytic scan does not "
    f"resolve it further and no prediction uses it.", sCaption))
S.append(RLImage(fig_cost(), width=160*mm, height=160*mm * 2.9 / 6.4))
S.append(P(
    f"Figure 1. Analytic cost curve: fraction of conversion candidates that would still need the full "
    f"fit versus the signal lost in stage 1. The curve is a cliff. Conversions sit inside the bands, "
    f"where {lp} ≈ −2.6 to −3.35. About 5% of a flat signal also falls inside the bands, so a stage-1 "
    f"budget of 1% cannot cut into the conversion plateau, while a budget of 5% removes nearly all of it.",
    sCaption))
S.append(P(
    f"Reading. With the frozen geometry, the in-band value of {lp} is ln[p<sub>sig</sub> · 2HW<sub>d</sub> "
    f"/ c<sub>d</sub>], between −2.6 (inner service bands) and −3.35 (densest sensor disks), and no vertex "
    f"can have {lp} below about −3.35. Signal that falls inside a band is indistinguishable from a "
    f"conversion in {lp}. A stage-1 cut therefore saves fits only once it is allowed to reject the "
    f"in-band signal. The idealised model ignores the kinematic part of {sz}, the non-flat signal z "
    f"distribution and the measured-position smearing of the fit term; the toy values will differ, which "
    f"is why the margins below are wide."))

S.append(P("4.2 Other Pre-Freeze Runs", sH2))
g0 = CL['g0']
for t in [
    f"• <b>G0 on the registered seeds (closure mode).</b> Arms T, M and M0 at all x, full tag and {lp} only: "
    f"{g0['n_rows']} rows, {g0['n_mismatches']} mismatches, maximum relative deviation "
    f"{g0['max_rel_deviation']:.0f} against the published v3.4 file (runtime {CL['runtime_s']:.0f} s). "
    f"These are published v3.4 values; the closure mode computes no combined or two-stage quantity.",
    "• <b>Smoke test (pre-freeze seed i = 0, not a registered seed).</b> All arms and x, combined and "
    "two-stage paths: finite values, the G1 structural checks, pass/fail only. No metric was printed or "
    "written.",
    f"• <b>Decision-logic tests (synthetic inputs only, {LT_N} cases, all passed).</b> The combined scan "
    f"equals a brute-force loop over thresholds and windows, including the tie rule; the {tp} = None slice "
    f"equals the one-dimensional scan; the stage-1 rule meets its target, is maximal, handles ties and keeps exactly ⌈ε*·n⌉ "
    f"vertices at the boundary for n from 20 to 50 000; G1 passes a numerical tie with a different "
    f"threshold and fails a real difference; "
    f"every prediction margin tie is REFUTED; the verdict rules and the G2 ceiling count (2/50 passes, "
    f"3/50 fails) behave as specified.",
    "• <b>No pilot.</b> Unlike v3.4, there was no pre-freeze run of the predicted quantities on any seeds "
    "other than the pass/fail smoke test above.",
]:
    S.append(P(t, sBullet))

# ── 5. Predictions ──
S.append(P("5. Hypothesis and Predictions", sH1))
S.append(P(
    f"<b>Hypothesis H<sub>3.5</sub>.</b> With the measured fit term, the position channel is already "
    f"used by the full tag: a combined cut adds little (C1). Its practical value is as a cheap first "
    f"stage. At a 5% stage-1 signal-loss budget it removes most conversion candidates before the fit (C2), "
    f"at a small cost in toy sensitivity (C3), and the two-stage scheme stays better than {lp} alone under "
    f"the overlay (C4).", sBox))
pr = [
    ["G0–G2", "Gate", "Reproduction, structure, ceiling", "Section 3.5"],
    ["C1", "Core", "Combined cut adds little (M, x = 0)", "mean g<sub>comb</sub> &lt; 0.01"],
    ["C2", "Core", "5% budget removes most fits (M, x = 0)", f"mean {ffit}(0.95) &lt; 0.25"],
    ["C3", "Core", "Two-stage sensitivity cost is small (M, x = 0)", f"mean[{UL2}(0.95) / {ULf}] &lt; 1.01"],
    ["C4", "Core", f"Two-stage beats {lp} alone under the overlay (M, x = 200)", f"mean[{ULp} / {UL2}(0.95)] &gt; 1"],
    ["S1", "Secondary", "A 1% budget saves less than half the fits (M, x = 0)", f"mean {ffit}(0.99) &gt; 0.5"],
    ["S2", "Secondary", "The cost proxy rises with the overlay (M)", f"mean[{ffit}(0.95, 400) − {ffit}(0.95, 0)] &gt; 0"],
    ["S3", "Secondary", "Two-stage cost stays small under the overlay (M, x = 200)", f"mean[{UL2}(0.95) / {ULf}] &lt; 1.02"],
    ["S4", "Secondary", "Results at x = 200 hold without the ad hoc fit noise (M0)",
     f"M0, x = 200: mean g<sub>comb</sub> &lt; 0.01, mean[{UL2}(0.95)/{ULf}] &lt; 1.02 and mean[{ULp}/{UL2}(0.95)] &gt; 1"],
    ["D1", "Diagnostic", "Truth-based fit term leaves more room for the combined cut",
     "mean[g<sub>comb</sub><super>T</super>(0) − g<sub>comb</sub><super>M</super>(0)] &gt; 0 (paired)"],
    ["D2", "Diagnostic", "Combined gain stays small under the overlay (M, x = 200)", "mean g<sub>comb</sub> &lt; 0.01"],
]
S.append(make_table(H(["ID", "Tier", "Prediction", "Criterion (means over 50 seeds)"]),
                    [[P(r[0], sTDB), P(r[1], sTD), P(r[2], sTDL), P(r[3], sTDL)] for r in pr],
                    [15*mm, 20*mm, 68*mm, 57*mm]))

S.append(P("5.1 Rationale and Margins", sH2))
S.append(P(
    f"<b>C1.</b> In arm M, a conversion whose measured position falls outside its band looks signal-like "
    f"in {lp} and in the measured {dL} at the same time, because both are functions of {zm} and {sz}; only "
    f"{dT} and the fit noise separate it from signal at the same position. A second cut on {lp} therefore "
    f"has little to add. Lowering {tf} to recover signal near the band edges also admits the "
    f"edge-smeared conversions, of which the analytic model puts about 8% above {lp} = −2. The margin of "
    f"0.01 is about a third of the 3.4% signal gap between the two tags (Table 1). C1 is one-sided: "
    f"g<sub>comb</sub> ≥ 0 by construction, and a gain of 0.01 or more refutes it."))
S.append(P(
    f"<b>C2 and S1.</b> The analytic {ffit}(0.95) at x = 0 is {A0['q_f_fit_0.95']:.3f} (Table 2); the margin "
    f"0.25 allows for a toy signal distribution with more in-band weight or wider conversion smearing "
    f"than the idealised model. {ffit}(0.99) is {A0['q_f_fit_0.99']:.2f} analytically. The 1% quantile "
    f"of signal {lp} falls on the in-band plateau, where it can cut only the densest bands; S1 requires "
    f"more than half of the fits to remain."))
S.append(P(
    f"<b>C3.</b> The signal that stage 1 removes at {epss} = 0.95 is the signal inside the bands "
    f"({lp} ≈ −3). The full tag rejects almost all of it already: at the v3.4 arm-M optimum ({lf} ≥ 28–29 "
    f"at x = 0) an in-band vertex would need {d3} ≳ 60, whereas the measured {dL} of a vertex inside a band "
    f"of half-width ≤ 6 mm with {sz} ≈ 1 mm is at most about 36 before noise. The re-optimised {tf} can "
    f"only help. The margin of 1% allows for in-band signal with a large {dT} or large fit noise."))
S.append(P(
    f"<b>C4, S2, S3.</b> {RM}(200) = {v34('M', 200, 'r_ul'):.4f} in v3.4, so C4 fails only if the two-stage "
    f"cost at x = 200 approaches 5%. At x = 200 the arm-M optimum is lower ({lf} ≥ 16), so more in-band "
    f"signal survives the full tag and stage 1 costs more; S3 allows 2%. The overlay widens {sz}, so more "
    f"conversions spill out of the bands and {ffit} rises (analytic {A0['q_f_fit_0.95']:.3f} → "
    f"{A400['q_f_fit_0.95']:.3f} from x = 0 to 400; S2)."))
S.append(P(
    f"<b>S4.</b> The fit noise of the v3.2 overlay is zero at x = 0, so arms M and M0 are identical there "
    f"(also in the published v3.4 file). S4 therefore tests the fit-noise sensitivity at x = 200, with "
    f"the x = 200 criteria of D2, S3 and C4 in arm M0."))
S.append(P(
    f"<b>D1, D2.</b> With the truth-based {dL}, an edge-smeared conversion keeps a small fit term although "
    f"its {lp} is high, so the two channels carry more independent information (removal-set overlap "
    f"0.04 against 0.18 in v3.4); D1 predicts a larger combined gain in arm T than in arm M. D2 repeats "
    f"C1 at x = 200. Secondary and Diagnostic predictions do not enter the verdict."))

S.append(P("5.2 Interpretation Map", sH2))
imap = [
    ["C1–C4 ✓", "SUPPORTED", f"In this toy the position channel adds little as a second cut but works as a cheap "
     f"first stage: at a 5% signal-loss budget most fits are avoided at under 1% sensitivity cost."],
    ["C2 ✓, C3 ✓; C1 or C4 ✗", "PARTIAL", f"The pre-selection result holds, but the combined cut gains 1% or "
     f"more (C1 ✗; the channels are less redundant than argued), or the two-stage scheme does not beat {lp} "
     f"alone at x = 200 (C4 ✗)."],
    ["C2 ✗ or C3 ✗", "NOT SUPPORTED", "A 5% stage-1 budget does not remove most fits, or it costs 1% or "
     "more in toy sensitivity: the economic argument for a position-based pre-selection is not supported "
     "in this toy."],
]
S.append(make_table(H(["Core outcome", "Verdict", "Reading"]),
                    [[P(a, sTD), P(b, sTDB), P(c, sTDL)] for a, b, c in imap], [36*mm, 28*mm, 96*mm]))

S.append(P("5.3 Decision Rules", sH2))
for t in [
    "• <b>Order.</b> One pass over seeds 50–99 computes all arms and x; G0, G1 and G2 are evaluated on its "
    "output before any prediction.",
    "• <b>Gate failures.</b> If G0 or G1 fails, every prediction is NOT EVALUATED and the run is reported "
    "as a code failure. If G2 fails, every prediction is NOT EVALUABLE and the verdict is INDETERMINATE "
    "(ceiling); all values are still reported.",
    "• <b>Thresholds.</b> Means are rounded to 10 decimals before comparison; a value equal to a margin "
    "counts as REFUTED (C1, D2: 0.01; C2: 0.25; C3: 1.01; C4: 1; S1: 0.5; S2, D1: 0; S3: 1.02).",
    "• <b>Non-finite values</b> give NOT EVALUABLE (null in the JSON), distinct from REFUTED.",
    "• <b>Overall verdict.</b> NOT EVALUATED if G0 or G1 fails; INDETERMINATE if G2 fails or any of C1–C4 "
    "is NOT EVALUABLE; NOT SUPPORTED if C2 or C3 is refuted; SUPPORTED if C1–C4 are all confirmed; PARTIAL "
    "otherwise. The runner writes the verdict to the scorecard CSV and the results JSON.",
    "• <b>Reporting.</b> All predictions, all {ε*} rows and all arms are reported, including the values at "
    "ε* = 0.90 that no prediction uses. Any deviation is listed in the post-registration.".replace('{ε*}', 'ε*'),
]:
    S.append(P(t, sBullet))

# ── 6. Limits ──
S.append(P("6. Interpretive Limits", sH1))
for t in [
    f"• {ffit} counts conversion candidates that reach the fit. It is not a CPU time, a trigger rate or a "
    f"cost in money: it ignores the cost of the stage-1 computation itself, track reconstruction, the "
    f"candidate multiplicity per event and any non-conversion background. Whether a saving in fits is a "
    f"saving in computing needs a timing study on real reconstruction software.",
    "• The trimming step uses the full tag on all conversions; it is kept fixed to isolate the selection "
    "and would not exist in a trigger.",
    f"• The UL proxy is decided by signal efficiency where B ≤ 2.25 (Section 2.1); a background-dominated "
    f"regime could rank the selections differently.",
    f"• {dT} still uses generated track directions; the overlay is the uncalibrated v3.2 overlay without "
    f"fake vertices; x is a toy label. The geometry is the CMS-like endcap of this series, not the LHCb VELO.",
    "• The predictions rest on an idealised analytic model and on reasoning about the published v3.4 "
    "values. They are tests made without data on the tested quantities; a refutation would show that the "
    "model or the reasoning missed a feature of the toy.",
]:
    S.append(P(t, sBullet))

# ── 7. Outputs ──
S.append(P("7. Archived Code and Outputs", sH1))
S.append(P(
    "run_v35_prereg.py (runner, with --closure and --smoke modes) with closure_run.log, smoke_run.log and "
    "v35_prefreeze_closure.json; analytic_expectations_v35.py with analytic_expectations_v35.json and its "
    "text output; logic_tests_v35.py with its output; generate_v35_prereg.py (this document); the "
    "unchanged v3.4, v3.3 and v3.2 modules, the published v3.4 and archived v3.2 per-seed files, and the "
    "three frozen modules. The runner verifies MD5s before running. The registered run writes "
    "v35_prereg_results.json, v35_prereg_per_seed.csv and v35_prereg_prediction_scorecard.csv."))

# ── 8. Future directions ──
S.append(P("8. Future Directions", sH1))
S.append(P("8.1 Programme after v3.5", sH2))
for t in [
    "• <b>From toy cost proxy to measured cost.</b> If a pre-selection saving appears here, the next step is "
    "a timing study with real reconstruction software: CPU time per event for the position term and the "
    "full fit, candidate multiplicities per event, and the trigger output rate at fixed signal efficiency.",
    "• <b>Adoption criterion.</b> A practical case for any tag needs, at the same signal efficiency, the "
    "background reduction, the expected search sensitivity, and the computing cost, stated together. A "
    "two-stage scheme must also report the signal lost in its first stage. v3.5 supplies the toy form of "
    "this comparison; the real one belongs to a detector-level study.",
    "• <b>Real-detector reconstruction.</b> The toy has no pattern recognition, fake vertices or alignment; "
    "the transverse fit-term component still uses generated directions. A VELO-like test (v4.0, v3.1 "
    "Sections 7.7, 7.10, 7.11) should use reconstructed vertices and tracks and a published material map "
    "[E9].",
    "• <b>Carried forward from v3.4 (not tested here).</b> Normalisation of the falling conversion median "
    f"{d3}; measured {dT}; timing-aware pile-up (LHCb Upgrade II); material-budget variation including the "
    "Upgrade II scenarios; independent strength axis and fake-vertex component; the geometry programme "
    "(VELO-like v4.0, FCC-ee-like v5.0). All directions carried in the v3.4 post-registration (Section 8.3) "
    "stay in force.",
]:
    S.append(P(t, sBullet))
S.append(P("8.2 Possible Implications for LHCb (Hypotheses, Not Tested Here)", sH2))
S.append(P("Carried forward from v3.2–v3.4. No version of this series is calibrated to an LHCb operating "
           "regime; these are open questions, not results.", sBox))
S.append(P(
    f"• <b>Upgrade I.</b> v3.4 measured that without overlay the position-only toy UL proxy is about 3.4% "
    f"higher than the full tag's. v3.5 asks the cost side of the same question: whether the position term "
    f"can serve as a cheap first stage rather than a replacement.", sBullet))
S.append(P(
    "• <b>Upgrade II.</b> The timing-aware overlay remains the next step for this hypothesis; v3.5 adds "
    "how the cost proxy changes with the overlay (S2).", sBullet))

# ── 9. DOI chain ──
S.append(P("9. DOI Chain", sH1))
chain = [
    ("<b>v3.5 prereg</b>", PREREG_DOI, "Combined and Two-Stage Discriminators with the Measured Fit Term (this document)"),
    ("v3.4 post-reg", V34_POST, "Measured-Quantity Fit Term on an Extended Threshold Grid — results (SUPPORTED)"),
    ("v3.4 prereg", V34_PRE, "Measured-Quantity Fit Term on an Extended Threshold Grid"),
    ("v3.3 post-reg", V33_POST, "Measured-Quantity Fit Term Under Toy Pile-Up — results"),
    ("v3.3 prereg", "10.5281/zenodo.24738080", "Measured-Quantity Fit Term Under Toy Pile-Up"),
    ("v3.2 post-reg", "10.5281/zenodo.24694717", f"{lp} Robustness Under Toy Pile-Up — results"),
    ("v3.2 prereg", "10.5281/zenodo.24650330", f"{lp} Robustness Under Toy Pile-Up"),
    ("v3.1 post-reg", "10.5281/zenodo.24627125", f"{lp}-Only Sensitivity &amp; C2 results"),
    ("v3.1 prereg", "10.5281/zenodo.24614000", f"{lp}-Only Sensitivity &amp; C2 prereg"),
]
S.append(make_table(H(["Version", "DOI", "Description"]),
                    [[P(a, sTDB if a.startswith('<b>') else sTD), P(b, sTD), P(c, sTDL)] for a, b, c in chain],
                    [28*mm, 50*mm, 82*mm]))
S.append(P("Earlier versions (v2.0–v3.0) are listed in the v3.1 pre-registration DOI chain.", sCaption))

# ── 10. References ──
REFS = [
    "[E1] J. Alimena et al., arXiv:2610.38932 [hep-ph] (2026).",
    "[E3] A. L. Read, J. Phys. G 28 (2002) 2693.",
    "[E5] NumPy v1.26, numpy.org. [E6] ReportLab v5.0.1, reportlab.com. [E7] SciPy v1.14, scipy.org.",
    "[E9] M. Alexander et al., JINST 13 (2018) P06008 [arXiv:1803.07466].",
    f"[I1] W. S. Paik, v3.4 post-registration, DOI: {V34_POST} (Section 8.1 new directions; Section 8.3, "
    "v3.1 §7.4 and §7.12 with update notes — motivate this study).",
    f"[I2] W. S. Paik, v3.4 pre-registration, DOI: {V34_PRE}.",
    f"[I3] W. S. Paik, v3.3 post-registration, DOI: {V33_POST}.",
]
S.append(KeepTogether([P("10. References", sH1), P(REFS[0], sRef)]))
for r in REFS[1:]:
    S.append(P(r, sRef))

S.append(Spacer(1, 5*mm))
S.append(HRFlowable(width="100%", thickness=0.5, color=GREY))
S.append(P(f"Frozen simulation modules unchanged since v3.0 (MD5-verified). Pre-registration: DOI "
           f"{PREREG_DOI}. Predecessor: DOI {V34_POST} (v3.4 post-registration).", sFooter))
doc.build(S)
print(OUT_PDF)
